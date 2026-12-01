"""F1 delivers only temporary text stand-ins for verified cases; no simulator opens."""

from __future__ import annotations

import copy
import hashlib
import json
import os
from dataclasses import replace
from pathlib import Path

import pytest

from sketch2sim.optim import economics
from sketch2sim.optim import pareto_delivery as delivery
from sketch2sim.optim.evaluator import LEDGER_NAME, Ledger, search_identity
from sketch2sim.optim.pareto_verification import (
    VerificationGeneration,
    VerificationResult,
    VerifiedPoint,
)
from sketch2sim.optim.settings import load_settings, settings_sha256

from .fake_hysys import no_real_hysys  # noqa: F401 (autouse native-dispatch guard)
from .test_evaluator import cs4_json


@pytest.fixture
def frozen(cs4_workbook):
    data = load_settings(cs4_workbook).data
    data["sha256"] = settings_sha256(data)
    return data


def _store(path, record):
    path.write_text(json.dumps(record, allow_nan=False), encoding="utf-8")


class UnitGeneration(VerificationGeneration):
    """Explicit upstream stand-in for isolated numeric and filesystem tests."""


@pytest.fixture(autouse=True)
def _unit_generation_seam(monkeypatch):
    real = delivery.pareto_verification.assert_verification_current

    def require_generation(folder, result):
        if isinstance(result.generation, UnitGeneration):
            return
        real(folder, result)

    monkeypatch.setattr(
        delivery.pareto_verification, "assert_verification_current", require_generation
    )


class Search:
    """F1 delivery in isolation. Genuine producer custody is tested separately below."""

    def __init__(self, root: Path, settings: dict, values=()):
        identity = search_identity("a" * 64, cs4_json(), settings)
        self.folder = root / "search" / identity.search_id
        self.folder.mkdir(parents=True)
        self.ledger = Ledger(self.folder)
        self.source_cases = self.folder / "verified"
        self.source_cases.mkdir()
        self.settings = settings
        self.record = {**identity.as_dict(), "search_id": identity.search_id}
        _store(self.folder / "search.json", self.record)
        rows, front = [], []
        for i, (capex, opex, carbon) in enumerate(values, 1):
            subject = {
                "eval_id": i,
                "origin": "base" if i == 1 else "densify",
                "x": {"temperature": float(i)},
                "tolerances": "search",
                "base_case_id": "bc-temp",
                "manifest_sha256": identity.manifest_sha256,
                "evaluator_inputs_sha256": "c" * 64,
                "settings_sha256": settings["sha256"],
                "gate": {
                    "status": "ok",
                    "slacks": {"T": 0.033},
                    "scaled_slacks": {"T": 0.0033},
                },
                "metrics": {
                    "capex_MUSD": capex,
                    "opex_MUSD_y": opex + 0.25,
                    "co2e_kg_t": carbon,
                    "purity": 0.995,
                    "energy_GJ_t": 8.5,
                },
            }
            rows.append(subject)
        for i, (capex, opex, carbon) in enumerate(values, 1):
            subject = rows[i - 1]
            verify = copy.deepcopy(subject)
            factor = settings["economics"]["contingency_fee_factor"]["value"]
            verify.update(
                origin="verify",
                verifies=i,
                tolerances="reporting",
                eval_id=len(values) + i,
                scale_factor=2.75,
                derived={"tac_MUSD_y": -9000},  # deliberately stale: F1 must recompute
                e2_breakdown={
                    "capex_by_unit_MUSD": {
                        "R": {
                            "bare_module": capex / factor,
                            "base_bare_module": capex / (2 * factor),
                        }
                    },
                    "prices_used": ["prices.toluene"],
                },
            )
            verify["metrics"]["opex_MUSD_y"] = opex
            rows.append(verify)
            front.append(VerifiedPoint(subject, verify, ("T",)))
            (self.source_cases / f"{i}.hsc").write_bytes(
                f"Synthetic reporting state for subject {i}\n".encode()
            )
        self.result = VerificationResult(
            search_id=identity.search_id,
            base_case_id="bc-temp",
            phase1_complete=True,
            status="verified_front" if values else "diagnostic_no_feasible",
            rows=tuple(rows),
            front=tuple(front),
            archive_ranges={
                k: 5.0
                for k in (
                    "capex_MUSD",
                    "opex_MUSD_y",
                    "co2e_kg_t",
                    "purity",
                    "energy_GJ_t",
                )
            },
            dispositions={},
            generation=UnitGeneration(
                (),
                tuple(
                    (
                        p.subject["eval_id"],
                        hashlib.sha256(
                            (
                                self.source_cases / f"{p.subject['eval_id']}.hsc"
                            ).read_bytes()
                        ).hexdigest(),
                    )
                    for p in front
                ),
                (),
                "1" * 64,
            ),
            membership_changed=(),
            diagnostic={},
            epsilon_g={"T": 0.0033},
            epsilon={
                k: 0.3
                for k in (
                    "capex_MUSD",
                    "opex_MUSD_y",
                    "co2e_kg_t",
                    "purity",
                    "energy_GJ_t",
                )
            },
        )
        self.persist()

    def persist(self):
        with (self.folder / LEDGER_NAME).open("wb") as stream:
            for row in self.result.rows:
                stream.write(json.dumps(row, allow_nan=False).encode() + b"\n")

    def publish(self, settings=None):
        return delivery.write_front(
            self.folder, self.result, self.settings if settings is None else settings
        )


def _snapshot(folder):
    paths = [
        folder / "pareto_front.json",
        folder / "recommended.hsc",
        *sorted((folder / "pareto").glob("*")),
    ]
    return {
        p.relative_to(folder).as_posix(): p.read_bytes() for p in paths if p.is_file()
    }


def _change(settings, field, value):
    out = copy.deepcopy(settings)
    node = out
    for key in field.split("."):
        node = node[key]
    node["value"] = value
    out["sha256"] = settings_sha256(out)
    return out


@pytest.mark.parametrize("values", [[], [(2, -4, 70)], [(1, -1, 90), (3, -7, 68)]])
def test_zero_one_two_fronts_save_exact_verified_bytes(tmp_path, frozen, values):
    case = Search(tmp_path, frozen, values)
    before = (case.folder / LEDGER_NAME).read_bytes()
    result = case.publish()
    assert [p["eval_id"] for p in result.points] == list(range(1, len(values) + 1))
    assert set(result.files_sha256) == set(_snapshot(case.folder)) - {
        "pareto_front.json"
    }
    assert (
        json.loads((case.folder / "pareto_front.json").read_bytes()) == result.as_json()
    )
    for p in result.points:
        i = p["eval_id"]
        src = (case.source_cases / f"{i}.hsc").read_bytes()
        assert (case.folder / p["hsc"]).read_bytes() == src
        assert result.files_sha256[p["hsc"]] == hashlib.sha256(src).hexdigest()
        assert json.loads((case.folder / f"pareto/point_{i}.json").read_bytes()) == p
        capex, opex, _ = values[i - 1]
        ann = p["derived"]["annualization"]
        assert p["derived"]["tac_MUSD_y"] == pytest.approx(opex + capex * ann["crf"])
        assert ann["price_years"] == [frozen["prices"]["toluene"]["source_year"]]
        assert ann["mixed_basis"] == ("prices.toluene" in frozen["basis_flags"])
        assert p["scale_factor"] == 2.75 and p["slacks_verified"] == {"T": 0.033}
    if values:
        assert result.recommended_ids and result.tac_minimal_ids
        chosen = result.selection["recommended_case_id"]
        if chosen is not None:
            assert (case.folder / "recommended.hsc").read_bytes() == (
                case.source_cases / f"{chosen}.hsc"
            ).read_bytes()
    else:
        assert not (case.folder / "recommended.hsc").exists()
    assert (case.folder / LEDGER_NAME).read_bytes() == before


def test_missing_verified_save_preserves_previous_delivery(tmp_path, frozen):
    case = Search(tmp_path, frozen, [(2, -4, 70), (4, -8, 90)])
    case.publish()
    previous = _snapshot(case.folder)
    (case.source_cases / "2.hsc").unlink()
    with pytest.raises(delivery.DeliveryError, match="no saved case"):
        case.publish()
    assert _snapshot(case.folder) == previous


@pytest.mark.parametrize("key", ["prices_used", "capex_by_unit_MUSD"])
def test_verified_breakdown_required_before_replacing_output(tmp_path, frozen, key):
    case = Search(tmp_path, frozen, [(5, 2, 45)])
    case.result.front[0].verify["e2_breakdown"].pop(key)
    case.persist()
    with pytest.raises(delivery.DeliveryError, match="provenance"):
        case.publish()
    assert not (case.folder / "pareto_front.json").exists()


def test_no_orphan_subject_or_cross_folder_case(tmp_path, frozen):
    case = Search(tmp_path, frozen, [(1, 3, 4), (2, 4, 3)])
    orphan = replace(case.result.front[0], verify=case.result.front[1].verify)
    case.result = replace(case.result, front=(orphan,))
    with pytest.raises(delivery.DeliveryError, match="matching"):
        case.publish()


def test_changed_ledger_or_unfrozen_and_changed_physics_refused(tmp_path, frozen):
    case = Search(tmp_path, frozen, [(4, 3, 2)])
    case.publish()
    before = _snapshot(case.folder)
    for bad in [
        dict(frozen, sha256=None),
        _change(frozen, "economics.interest_rate", 0.25),
    ]:
        with pytest.raises(delivery.DeliveryError, match="settings"):
            case.publish(bad)
    with (case.folder / LEDGER_NAME).open("ab") as stream:
        stream.write(b'{"eval_id":')
    with pytest.raises(delivery.DeliveryError, match="truncated"):
        case.publish()
    assert _snapshot(case.folder) == before


def test_refuses_untracked_or_edited_deliveries(tmp_path, frozen):
    case = Search(tmp_path, frozen, [(4, 3, 2)])
    case.publish()
    extra = case.folder / "pareto" / "my_notes.md"
    extra.write_text("keep", encoding="utf-8")
    with pytest.raises(delivery.DeliveryError, match="file list"):
        case.publish()
    assert extra.read_text(encoding="utf-8") == "keep"
    extra.unlink()
    published = case.folder / "pareto/point_1.hsc"
    published.write_bytes(b"edited")
    with pytest.raises(delivery.DeliveryError, match="recorded bytes"):
        case.publish()
    assert published.read_bytes() == b"edited"


def test_changed_source_case_does_not_replace_previous_bytes(tmp_path, frozen):
    case = Search(tmp_path, frozen, [(4, 3, 2)])
    case.publish()
    old = _snapshot(case.folder)
    (case.source_cases / "1.hsc").write_bytes(b"new")
    with pytest.raises(delivery.DeliveryError, match="changed since"):
        case.publish()
    assert _snapshot(case.folder) == old


def test_linked_source_is_refused_without_reading_it(tmp_path, frozen):
    case = Search(tmp_path, frozen, [(4, 3, 2)])
    original = case.source_cases / "1.hsc"
    alias = tmp_path / "ordinary-test-bytes.hsc"
    try:
        os.link(original, alias)
    except OSError as error:
        pytest.skip(f"test filesystem does not support hard links: {error}")
    with pytest.raises(delivery.DeliveryError, match="ordinary unlinked"):
        case.publish()
    assert not (case.folder / "pareto_front.json").exists()


def test_weight_change_selects_the_multiplied_minimax_without_new_solves(
    tmp_path, frozen
):
    case = Search(tmp_path, frozen, [(1, 10, 50), (10, 1, 50)])
    initial = case.publish()
    assert initial.recommended_ids == (1, 2)
    assert initial.selection["recommended_case_id"] == 1
    paid = (case.folder / LEDGER_NAME).read_bytes()
    reweighted = _change(frozen, "run.weights.capex_MUSD", 9.0)
    updated = case.publish(reweighted)
    assert updated.selection["asf_alternatives"]["multiplication"]["ids"] == [1]
    assert updated.selection["asf_alternatives"]["division"]["ids"] == [2]
    assert updated.recommended_ids == (1,)
    assert updated.selection["recommended_case_id"] == 1
    assert updated.selection["recommendation_status"] == "selected"
    assert updated.selection["weights"]["capex_MUSD"] == 9.0
    assert "zero weight" in updated.selection["weight_convention"]
    assert (case.folder / "recommended.hsc").read_bytes() == (
        case.source_cases / "1.hsc"
    ).read_bytes()
    assert (
        json.loads((case.folder / "pareto_front.json").read_bytes())["selection"]
        == updated.selection
    )
    assert (case.folder / LEDGER_NAME).read_bytes() == paid
    with pytest.raises(delivery.DeliveryError, match="changed"):
        with delivery.presentation_lock(case.folder, expected=initial):
            pytest.fail("stale report entered its commit")
    with delivery.presentation_lock(case.folder, expected=updated):
        with pytest.raises(delivery.DeliveryError, match="another"):
            case.publish()


def test_zero_weight_dimensions_preserve_every_minimax_tie(tmp_path, frozen):
    case = Search(tmp_path, frozen, [(2, 9, 1), (2, 1, 9), (4, 0, 0.5)])
    settings = _change(frozen, "run.weights.capex_MUSD", 3.5)
    settings = _change(settings, "run.weights.opex_MUSD_y", 0.0)
    settings = _change(settings, "run.weights.co2e_kg_t", 0.0)
    out = case.publish(settings)
    assert out.recommended_ids == (1, 2)
    assert out.selection["asf_scores"] == {"1": 0.0, "2": 0.0, "3": 3.5}
    assert out.selection["weights"] == dict(
        zip(delivery.PROCESS_OBJECTIVES, (3.5, 0.0, 0.0), strict=True)
    )
    assert out.selection["recommended_case_id"] == 1
    assert (case.folder / "recommended.hsc").read_bytes() == (
        case.source_cases / "1.hsc"
    ).read_bytes()


def test_historical_selection_is_read_only_until_explicit_rerender(tmp_path, frozen):
    case = Search(tmp_path, frozen, [(1, 10, 50), (10, 1, 50)])
    settings = _change(frozen, "run.weights.capex_MUSD", 9.0)
    out = case.publish(settings)
    # Reproduce the previous F1 format for a genuine disagreement between the readings.
    selection = dict(out.selection)
    del selection["weight_convention"], selection["estimator_disclosure"]
    selection.update(
        recommended_ids=[],
        recommended_case_id=None,
        recommendation_status="owner_decision_needed",
    )
    old_files = dict(out.files_sha256)
    del old_files["recommended.hsc"]
    (case.folder / "recommended.hsc").unlink()
    historical = replace(out, selection=selection, files_sha256=old_files)
    _store(case.folder / "pareto_front.json", historical.as_json())
    before = _snapshot(case.folder)
    with delivery.presentation_lock(case.folder, expected=historical):
        assert historical.recommended_ids == ()
    assert _snapshot(case.folder) == before
    paid = case.ledger.path.read_bytes()
    updated = case.publish(settings)
    assert updated.recommended_ids == (1,)
    assert historical.recommended_ids == ()
    assert updated.verification_sha256 == historical.verification_sha256
    assert all(updated.files_sha256[k] == v for k, v in old_files.items())
    assert case.ledger.path.read_bytes() == paid


def test_delivery_carries_every_estimator_difference_from_its_verification(
    tmp_path, frozen
):
    from dataclasses import dataclass, field

    @dataclass(frozen=True)
    class DisclosedResult(VerificationResult):
        """Detached X23 result supplied by the unit-generation fixture."""

        estimator_disclosure: dict = field(default_factory=dict)

    case = Search(tmp_path, frozen, [(2, 5, 80), (2.01, 5, 80)])
    case.result = replace(
        case.result,
        front=(replace(case.result.front[0], at_limit=()),),
        epsilon_g={"T": 0.0},
    )
    on_front = {"on_front": True, "at_limit": [], "disposition": "verified_front"}
    differences = [
        {
            "eval_id": 1,
            "nearest_rank": on_front,
            "linear": {**on_front, "at_limit": ["T"]},
            "affected_objectives": [],
            "affected_constraints": ["T"],
        },
        {
            "eval_id": 2,
            "nearest_rank": {
                "on_front": False,
                "at_limit": [],
                "disposition": "dominated",
            },
            "linear": on_front,
            "affected_objectives": ["capex_MUSD"],
            "affected_constraints": [],
        },
    ]
    disclosure = {
        "official_estimator": "nearest_rank",
        "alternative_estimator": "linear",
        "percentile": 95,
        "status": "complete",
        "components": {"objectives": {}, "constraints": {}},
        "differences": differences,
    }
    case.result = DisclosedResult(
        **(vars(case.result) | {"estimator_disclosure": disclosure})
    )
    out = case.publish()
    stored = json.loads((case.folder / "pareto_front.json").read_bytes())
    assert out.selection["estimator_disclosure"] == disclosure
    assert stored["selection"]["estimator_disclosure"] == disclosure
    assert [point["eval_id"] for point in out.points] == [1]


def test_zero_weights_do_not_mask_negative_scenario_departures():
    weights = dict(zip(delivery.PROCESS_OBJECTIVES, (2, 0, 0), strict=True))
    got = delivery.achievement_choices({1: [-0.5, 2, 4], 2: [-0.1, 0, 0]}, weights)
    assert got["asf_alternatives"]["multiplication"]["ids"] == [1]
    assert got["asf_alternatives"]["division"]["ids"] == [2]
    assert got["recommended_ids"] == [1]
    assert got["asf_scores"] == {"1": -1.0, "2": -0.2}


def test_co_minimal_carbon_baselines_have_explicit_definedness(tmp_path, frozen):
    case = Search(
        tmp_path,
        frozen,
        [(2, -4, 100), (2, -4, 50), (3, 0, 60), (3, 0, 40), (2, -4, 50)],
    )
    result = case.publish()
    assert result.tac_minimal_ids == (1, 2, 5)
    assert result.selection["extreme_ids"]["capex_MUSD"] == [2, 5]
    assert all(
        p["derived"]["implied_carbon_price_USD_tCO2e"] is None for p in result.points
    )
    prices = result.selection["carbon_by_baseline"]
    assert prices["3"]["1"] > 0 and prices["3"]["2"] is None
    assert prices["4"]["1"] > 0 and prices["4"]["2"] > prices["4"]["1"]
    assert all(
        r["tac_minimal_ids"] == [1, 2, 5]
        for r in delivery.finance_sensitivities(result, frozen)
    )
    assert any(
        r["kind"] == "payback" for r in delivery.finance_sensitivities(result, frozen)
    )


def test_unique_tac_carbon_in_USD_per_tonne_of_co2_and_finance(tmp_path, frozen):
    case = Search(tmp_path, frozen, [(2, -2, 100), (5, -1, 40), (10, -4, 150)])
    result = case.publish()
    baseline = next(p for p in result.points if p["tac_minimal"])
    low = result.points[1]
    expected = (
        1000
        * (low["derived"]["tac_USD_t"] - baseline["derived"]["tac_USD_t"])
        / (baseline["metrics_verified"]["co2e_kg_t"] - 40)
    )
    assert low["derived"]["implied_carbon_price_USD_tCO2e"] == pytest.approx(expected)
    for row in delivery.finance_sensitivities(result, frozen):
        charge = (
            1 / row["n_payback"]
            if row["kind"] == "payback"
            else economics.crf(row["interest_rate"], row["n_life"])
        )
        for point in result.points:
            i = str(point["eval_id"])
            observed = point["metrics_verified"]
            assert row["tac_MUSD_y"][i] == pytest.approx(
                observed["capex_MUSD"] * charge + observed["opex_MUSD_y"]
            )


def test_discrepancy_uses_archive_range_and_marks_unmeasurable_channels(
    tmp_path, frozen
):
    case = Search(tmp_path, frozen, [(2, -2, 100)])
    point = case.publish().points[0]
    assert point["verification"]["max_diff_over_range"] == pytest.approx(0.25 / 5)
    assert point["verification"]["within_epsilon"] is True
    case.result.archive_ranges["opex_MUSD_y"] = 0
    second = case.publish().points[0]
    assert second["verification"]["max_diff_over_range"] is None
    assert "opex_MUSD_y" in second["notes"]
    case.result.front[0].verify["metrics"]["purity"] = None
    case.persist()
    third = case.publish().points[0]
    assert third["verification"]["within_epsilon"] is None
    assert "purity" in third["notes"]
    case.result.epsilon["opex_MUSD_y"] = 0
    assert case.publish().points[0]["verification"]["within_epsilon"] is False


def test_high_tradeoff_uses_normalized_matrix_and_published_ids(tmp_path, frozen):
    values = [
        (1.0, 18.0, 4.0),
        (4.0, 7.0, 3.0),
        (9.0, 5.0, 1.0),
        (12.0, 2.0, 1.5),
        (10.0, 1.0, 5.0),
    ]
    result = Search(tmp_path, frozen, values).publish()
    import numpy as np
    from pymoo.mcdm.high_tradeoff import HighTradeoffPoints

    physical = np.asarray(values)
    expected = HighTradeoffPoints().do(
        (physical - physical.min(axis=0))
        / (physical.max(axis=0) - physical.min(axis=0))
    )
    expected = [] if expected is None else sorted(i + 1 for i in expected)
    assert result.selection["knee_ids"] == expected
    assert [p["eval_id"] for p in result.points if p["knee"]] == expected


def test_empty_rerender_retires_only_prior_delivery_and_preserves_sources(
    tmp_path, frozen
):
    case = Search(tmp_path, frozen, [(4, 3, 2), (6, 2, 1)])
    case.publish()
    case.result = replace(case.result, front=(), status="diagnostic_no_feasible")
    empty = case.publish()
    assert empty.points == () and list((case.folder / "pareto").iterdir()) == []
    assert not (case.folder / "recommended.hsc").exists()
    assert len(list(case.source_cases.iterdir())) == 2


@pytest.mark.parametrize("crash", [False, True])
def test_normal_exception_and_interrupted_process_reopen_one_generation(
    tmp_path, frozen, monkeypatch, crash
):
    case = Search(tmp_path, frozen, [(1, 10, 50), (10, 1, 50)])
    first = case.publish()
    before = _snapshot(case.folder)
    next_settings = _change(frozen, "run.weights.capex_MUSD", 9.0)
    original = os.replace
    attempted = []
    recover = delivery._recover

    def fault(source, target):
        if (
            not attempted
            and Path(source).parent.name == "new"
            and Path(source).name == "pareto"
        ):
            attempted.append(True)
            raise OSError("synthetic failed rename")
        original(source, target)

    with monkeypatch.context() as patch:
        patch.setattr(os, "replace", fault)
        if crash:

            def lost_process(folder):
                if attempted:
                    raise SystemExit("simulated process died before finally")
                return recover(folder)

            patch.setattr(delivery, "_recover", lost_process)
        with pytest.raises(SystemExit if crash else OSError):
            case.publish(next_settings)
    assert attempted
    if crash:
        assert not (case.folder / "pareto_front.json").exists()
        with delivery.presentation_lock(case.folder, expected=first):
            pass
    assert _snapshot(case.folder) == before
    assert case.publish(next_settings).recommended_ids == (1,)


def test_legacy_search_uses_original_authenticated_sources(frozen, tmp_path):
    case = Search(tmp_path, frozen, [(2, 3, 4)])
    identity = search_identity("a" * 64, cs4_json(), frozen)
    case.result = replace(case.result, identity=identity)
    _store(case.folder / "search.json", {"search_id": identity.search_id})
    assert case.publish().points[0]["eval_id"] == 1
    with pytest.raises(delivery.DeliveryError, match="settings"):
        case.publish(_change(frozen, "economics.interest_rate", 0.22))


def test_rule_findings_keep_source_and_do_not_change_front(frozen, tmp_path):
    case = Search(tmp_path, frozen, [(2, 3, 4)])
    variables = cs4_json()
    v = variables["variables"][0]
    case.result.front[0].subject["x"] = {v["id"]: v["lower"]}
    screening = {
        "variables": {
            v["id"]: {
                "kept": True,
                "one_signed": True,
                "reason": "all retained effects agree",
            }
        }
    }
    findings = delivery.plausibility_findings(case.result, variables, screening)
    assert all(f["subject_eval_id"] == 1 for f in findings)
    assert any(
        f["criterion"] == "variable at bound"
        and f["disposition"] == "at bound"
        and f["source"] == v["provenance"]
        for f in findings
    )
    assert any(
        f["criterion"] == "one_signed"
        and f["disposition"] == "no modelled penalty opposes it"
        for f in findings
    )
    assert any(
        f["criterion"] == "energy-balance closure" and "unavailable" in f["disposition"]
        for f in findings
    )


def test_normal_verification_feeds_delivery_then_read_only_weight_rerender(
    tmp_path, frozen, monkeypatch
):
    """Use X23's inert E1 port with real SearchRecord, Ledger, A11b and C0 settings."""
    from sketch2sim.optim.pareto_verification import verify_front

    from . import test_pareto_verification as standin

    monkeypatch.setenv("TORCH_EXTENSIONS_DIR", str(tmp_path / "torch-extensions"))
    simulation = standin.Nominal(tmp_path, frozen_settings=frozen)
    frozen = simulation.settings
    append = simulation.ledger.append

    def with_costs(row):
        if row["origin"] == "verify":
            capital = row["metrics"]["capex_MUSD"]
            factor = frozen["economics"]["contingency_fee_factor"]["value"]
            row["e2_breakdown"] = {
                "capex_by_unit_MUSD": {
                    "fixture": {
                        "bare_module": capital / factor,
                        "base_bare_module": capital / factor,
                    }
                },
                "prices_used": ["prices.toluene"],
            }
        return append(row)

    monkeypatch.setattr(simulation.ledger, "append", with_costs)
    simulation.design()
    a = simulation.row("backbone", (2.0, -3.0, 100.0), 0.0)
    b = simulation.row("backbone", (5.0, -8.0, 80.0), 0.0)
    observed = simulation.run()
    assert observed.status == "verified_front"
    out = delivery.write_front(simulation.folder, observed, frozen)
    assert set(p["eval_id"] for p in out.points) == {a["eval_id"], b["eval_id"]}
    paid = list(simulation.calls)
    before = simulation.ledger.path.read_bytes()
    new_settings = _change(frozen, "run.weights.capex_MUSD", 9.0)
    simulation.register_settings(new_settings, "r-render")
    replay = verify_front(
        simulation.record,
        simulation.variables,
        new_settings,
        base_case_id=simulation.base_case_id,
        manifest_sha256=standin.SHA,
    )
    updated = delivery.write_front(simulation.folder, replay, new_settings)
    assert updated.recommended_ids == (a["eval_id"],)
    assert (simulation.folder / "recommended.hsc").read_bytes() == (
        simulation.folder / "verified" / f"{a['eval_id']}.hsc"
    ).read_bytes()
    assert simulation.calls == paid and simulation.ledger.path.read_bytes() == before


def test_two_independent_tied_sources_with_equal_avoided_cost(frozen, tmp_path):
    result = Search(
        tmp_path, frozen, [(2, -4, 100), (2, -4, 100), (4, 0, 80)]
    ).publish()
    common = result.points[-1]["derived"]["implied_carbon_price_USD_tCO2e"]
    assert common is not None and common > 0
    assert result.selection["carbon_by_baseline"]["3"] == {"1": common, "2": common}


def test_asf_exact_ties_and_extreme_inputs_keep_finite_or_exact_scores():
    from sys import float_info

    points = {1: [1.0, 0.0, 0.0], 2: [0.0, 1.0, 0.0]}
    weights = dict(
        zip(delivery.PROCESS_OBJECTIVES, (float_info.max, 5e-324, 1.0), strict=True)
    )
    got = delivery.achievement_choices(points, weights)
    assert got["asf_alternatives"]["multiplication"]["ids"] == [2]
    assert got["asf_alternatives"]["division"]["ids"] == [1]
    assert got["recommended_ids"] == [2]
    json.dumps(got, allow_nan=False)


def test_f2_only_finance_rows_can_change_without_altering_f1(tmp_path, frozen):
    case = Search(tmp_path, frozen, [(2, -4, 100), (20, -5, 20)])
    original = case.publish()
    first = delivery.finance_sensitivities(original, frozen)
    files = _snapshot(case.folder)
    new = copy.deepcopy(frozen)
    new["economics"]["n_payback"]["value"] = 4
    new["economics"]["payback_charge"]["value"] = 0.25
    row = new["economics"]["sensitivity"][0]
    row["interest_rate"] = 0.5
    row["crf"] = economics.crf(0.5, row["n_life"])
    new["sha256"] = settings_sha256(new)
    second = delivery.finance_sensitivities(original, new)
    assert first != second and second[-1]["capital_charge"] == 0.25
    assert case.publish(new).as_json() == original.as_json()
    assert _snapshot(case.folder) == files
    with pytest.raises(delivery.DeliveryError, match="incompatible"):
        delivery.finance_sensitivities(
            original, _change(frozen, "economics.interest_rate", 0.22)
        )


def test_untrusted_limit_membership_is_rejected(tmp_path, frozen):
    case = Search(tmp_path, frozen, [(1, -2, 3)])
    p = case.result.front[0]
    case.result = replace(case.result, front=(replace(p, at_limit=()),))
    with pytest.raises(delivery.DeliveryError, match="at-limit evidence"):
        case.publish()
    p.verify["gate"]["slacks"]["T"] = -10
    p.verify["gate"]["scaled_slacks"]["T"] = -1
    case.persist()
    with pytest.raises(delivery.DeliveryError, match="slack tolerance"):
        case.publish()


def test_link_count_guard_is_exercised_when_native_link_creation_is_forbidden(
    tmp_path, frozen, monkeypatch
):
    from types import SimpleNamespace

    case = Search(tmp_path, frozen, [(2, -2, 3)])
    target = case.source_cases / "1.hsc"
    original = Path.lstat

    def linked(path, *args, **kwargs):
        actual = original(path, *args, **kwargs)
        return (
            SimpleNamespace(
                st_mode=actual.st_mode,
                st_file_attributes=getattr(actual, "st_file_attributes", 0),
                st_nlink=2,
            )
            if path == target
            else actual
        )

    monkeypatch.setattr(Path, "lstat", linked)
    with pytest.raises(delivery.DeliveryError, match="ordinary unlinked"):
        case.publish()


@pytest.mark.parametrize("where", ["preference", "payback", "sensitivity"])
def test_report_only_inputs_must_still_match_C0_units_and_types(
    tmp_path, frozen, where
):
    case = Search(tmp_path, frozen, [(2, 3, 4)])
    got = case.publish()
    revised = copy.deepcopy(frozen)
    if where == "preference":
        revised["run"]["weights"]["capex_MUSD"]["unit"] = "MUSD"
    elif where == "payback":
        revised["economics"]["n_payback"]["unit"] = "months"
    else:
        row = revised["economics"]["sensitivity"][0]
        row["n_life"] = 1.5
        row["crf"] = economics.crf(row["interest_rate"], 1.5)
    revised["sha256"] = settings_sha256(revised)
    with pytest.raises(delivery.DeliveryError):
        if where == "preference":
            case.publish(revised)
        else:
            delivery.finance_sensitivities(got, revised)


def test_physical_subnormal_slacks_keep_their_sign_f1_delivery_unit(tmp_path, frozen):
    case = Search(tmp_path, frozen, [(2, -2, 3)])
    eps = {"T": 0.0}
    p = case.result.front[0]
    p.verify["gate"]["slacks"]["T"] = 5e-324
    p.verify["gate"]["scaled_slacks"]["T"] = 5e-324 / 10
    case.result = replace(case.result, epsilon_g=eps, front=(replace(p, at_limit=()),))
    case.persist()
    assert case.publish().points[0]["at_limit"] == []
    p.verify["gate"]["slacks"]["T"] = -5e-324
    p.verify["gate"]["scaled_slacks"]["T"] = -5e-324 / 10
    case.persist()
    with pytest.raises(delivery.DeliveryError, match="slack tolerance"):
        case.publish()


def test_no_unissued_verification_result_can_reach_publication(tmp_path, frozen):
    case = Search(tmp_path, frozen, [(2, -2, 3)])
    case.result = replace(case.result, generation=None)
    with pytest.raises(
        (delivery.DeliveryError, delivery.pareto_verification.VerificationError)
    ):
        case.publish()
    assert not (case.folder / "pareto").exists()


def test_copy_checked_against_observed_bytes_before_first_publication(
    tmp_path, frozen, monkeypatch
):
    case = Search(tmp_path, frozen, [(2, -2, 3)])
    copy_case = delivery._copy_case

    def changed_between_read_and_copy(source, target):
        source.write_bytes(b"replacement between observation and delivery")
        return copy_case(source, target)

    monkeypatch.setattr(delivery, "_copy_case", changed_between_read_and_copy)
    with pytest.raises(delivery.DeliveryError, match="changed since F1 observed"):
        case.publish()
    assert not (case.folder / "pareto_front.json").exists()


def test_first_observation_remains_pinned_when_case_leaves_then_reenters(
    tmp_path, frozen
):
    case = Search(tmp_path, frozen, [(2, -2, 3)])
    front = case.result
    original = case.publish().observed_cases_sha256
    case.result = replace(front, front=(), status="diagnostic_no_feasible")
    assert case.publish().observed_cases_sha256 == original
    save = case.source_cases / "1.hsc"
    save.write_bytes(b"changed historical save")
    replacement = hashlib.sha256(save.read_bytes()).hexdigest()
    case.result = replace(
        front, generation=replace(front.generation, cases=((1, replacement),))
    )
    with pytest.raises(delivery.DeliveryError, match="first observed"):
        case.publish()
    assert not (case.folder / "recommended.hsc").exists()


def test_live_e1_owner_can_present_without_reacquiring_its_lock(tmp_path):
    from .test_evaluator import build

    _, e1 = build(tmp_path, folder=tmp_path / "run" / "search" / ("a" * 64))
    try:
        with pytest.raises(delivery.DeliveryError, match="another"):
            with delivery.presentation_lock(e1.ledger.folder):
                pytest.fail("a second unowned E1 lock was acquired")
        with delivery.presentation_lock(e1.ledger.folder, evaluator=e1):
            with pytest.raises(delivery.DeliveryError, match="another"):
                with delivery.presentation_lock(e1.ledger.folder, evaluator=e1):
                    pytest.fail("the presentation lock was reentered")
        other = e1.ledger.folder.parent / ("b" * 64)
        other.mkdir()
        with pytest.raises(delivery.DeliveryError, match="owner"):
            with delivery.presentation_lock(other, evaluator=e1):
                pytest.fail("a foreign E1 owner was accepted")
    finally:
        e1.close()


def _produced_case(tmp_path, frozen, monkeypatch, *, raw_slack=5e-324):
    """A genuine stopped E3 search on X23's inert process-shaped evaluator."""
    from .test_pareto_verification import produced_nominal

    monkeypatch.setenv("TORCH_EXTENSIONS_DIR", str(tmp_path / "torch-extensions"))
    sim = produced_nominal(tmp_path, monkeypatch, frozen_settings=frozen, feasible=1)
    append = sim.ledger.append

    def with_e2_breakdown(row):
        if row["origin"] == "verify":
            capex = row["metrics"]["capex_MUSD"]
            factor = sim.settings["economics"]["contingency_fee_factor"]["value"]
            row["e2_breakdown"] = {
                "capex_by_unit_MUSD": {
                    "fixture": {
                        "bare_module": capex / factor,
                        "base_bare_module": capex / factor,
                    }
                },
                "prices_used": ["prices.toluene"],
            }
        return append(row)

    monkeypatch.setattr(sim.ledger, "append", with_e2_breakdown)
    for row in sim.ledger.rows:
        if row["origin"] in delivery.SEARCH_ORIGINS and row.get("metrics") is not None:
            sim.outcomes[row["eval_id"]] = (
                [row["metrics"][k] for k in delivery.PROCESS_OBJECTIVES],
                raw_slack,
                None,
            )
    return sim, sim.run()


@pytest.mark.parametrize("raw_slack,accepted", [(5e-324, True), (-5e-324, False)])
def test_genuine_f1_to_f2_custody_preserves_subnormal_slack(
    tmp_path, frozen, monkeypatch, raw_slack, accepted
):
    sim, result = _produced_case(tmp_path, frozen, monkeypatch, raw_slack=raw_slack)
    assert isinstance(result.generation, VerificationGeneration)
    assert not isinstance(result.generation, UnitGeneration)
    assert result.epsilon_g[sim.constraint] == 0
    front = delivery.write_front(sim.folder, result, sim.settings)
    assert bool(front.points) is accepted
    if accepted:
        for p in front.points:
            assert p["slacks_verified"][sim.constraint] == raw_slack
            assert sim.constraint not in p["at_limit"]
    else:
        assert "verified_slack_below_tolerance" in result.dispositions.values()


def test_reopened_e3_without_a_new_row_refuses_both_publications(
    tmp_path, frozen, monkeypatch
):
    sim, result = _produced_case(tmp_path, frozen, monkeypatch)
    out = delivery.write_front(sim.folder, result, sim.settings)
    prior = _snapshot(sim.folder)
    paid = sim.ledger.path.read_bytes()
    sim.record.set("stop_rule", None)
    assert sim.ledger.path.read_bytes() == paid
    with pytest.raises(delivery.DeliveryError, match="generation"):
        delivery.write_front(sim.folder, result, sim.settings)
    with pytest.raises(delivery.DeliveryError, match="generation"):
        with delivery.presentation_lock(sim.folder, expected=out, verification=result):
            pytest.fail("a stale terminal generation was presented")
    assert _snapshot(sim.folder) == prior


def test_first_case_changed_after_staging_rollback_before_index_commit(
    tmp_path, frozen, monkeypatch
):
    sim, result = _produced_case(tmp_path, frozen, monkeypatch)
    subject = result.front[0].subject["eval_id"]
    target = sim.folder / "verified" / f"{subject}.hsc"
    replace_file = os.replace
    changed = []

    def substitute_on_install(src, dst):
        replace_file(src, dst)
        if (
            not changed
            and Path(src).parent.name == "new"
            and Path(src).name == "pareto"
        ):
            changed.append(True)
            target.write_bytes(b"synthetic replacement before index commit")

    monkeypatch.setattr(os, "replace", substitute_on_install)
    with pytest.raises(delivery.DeliveryError, match="generation"):
        delivery.write_front(sim.folder, result, sim.settings)
    assert changed and not (sim.folder / "pareto_front.json").exists()
    assert not (sim.folder / "recommended.hsc").exists()


def test_pre_generation_index_seeds_retained_case_observations(tmp_path, frozen):
    case = Search(tmp_path, frozen, [(3, -2, 4)])
    original = case.publish()
    path = case.folder / "pareto_front.json"
    old = json.loads(path.read_bytes())
    del old["verification_sha256"], old["observed_cases_sha256"]
    _store(path, old)
    case.result = replace(case.result, front=(), status="diagnostic_no_feasible")
    assert case.publish().observed_cases_sha256 == original.observed_cases_sha256


def test_freshly_observed_reentry_cannot_replace_a_prior_e3_case(
    tmp_path, frozen, monkeypatch
):
    from sketch2sim.optim.pareto_verification import verify_front

    sim, original = _produced_case(tmp_path, frozen, monkeypatch)
    delivered = delivery.write_front(sim.folder, original, sim.settings)
    idx = original.front[0].subject["eval_id"]
    old_pin = delivered.observed_cases_sha256[str(idx)]
    stopped = sim.record.get("stop_rule")
    sim.record.set("stop_rule", None)

    def observe():
        return verify_front(
            sim.record,
            sim.variables,
            sim.settings,
            base_case_id=sim.base_case_id,
            manifest_sha256=sim.search_identity.manifest_sha256,
        )

    incomplete = observe()
    assert incomplete.status == "search_incomplete" and not incomplete.front
    hidden = delivery.write_front(sim.folder, incomplete, sim.settings)
    assert hidden.observed_cases_sha256[str(idx)] == old_pin
    case = sim.folder / "verified" / f"{idx}.hsc"
    case.write_bytes(b"substituted cold case from a later observation")
    sim.record.set("stop_rule", stopped)
    reentered = observe()
    assert reentered.front and dict(reentered.generation.cases)[idx] != old_pin
    with pytest.raises(delivery.DeliveryError, match="first observed"):
        delivery.write_front(sim.folder, reentered, sim.settings)
    assert not (sim.folder / "recommended.hsc").exists()


def test_genuine_aggregate_only_search_keeps_authenticated_delivery(
    tmp_path, frozen, monkeypatch
):
    from sketch2sim.optim.engine.record import SearchRecord
    from sketch2sim.optim.pareto_verification import verify_front

    sim, _ = _produced_case(tmp_path, frozen, monkeypatch)
    record = sim.record.data.copy()
    for key in sim.search_identity.as_dict():
        record.pop(key)
    _store(sim.folder / "search.json", record)
    historical = verify_front(
        SearchRecord(sim.folder),
        sim.variables,
        sim.settings,
        base_case_id=sim.base_case_id,
        manifest_sha256=sim.search_identity.manifest_sha256,
    )
    delivered = delivery.write_front(sim.folder, historical, sim.settings)
    assert len(delivered.points) == 1
    with delivery.presentation_lock(
        sim.folder, expected=delivered, verification=historical
    ):
        assert delivered.verification_sha256 == delivery._generation_digest(historical)
