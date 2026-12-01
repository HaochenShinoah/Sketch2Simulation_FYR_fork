"""Source-backed synthetic economic evidence on ordinary offline W9 reports."""

import hashlib
import json
from copy import deepcopy
from itertools import product

import pytest

from sketch2sim.optim import scenario_evidence as w9
from sketch2sim.optim.scenario_materiality import materiality_basis, variant_materiality
from sketch2sim.optim.settings.loader import canonical_json

from .fake_hysys import no_real_hysys  # noqa: F401
from .test_scenario_evidence import (
    REG,
    args,
    native,
    nominal_search_id,
    store_native,
    subjects,
    variant_result,
)


def estimate():
    return {
        "estimate_class": "synthetic study class",
        "status": "verified",
        "accuracy_bounds": {"lower_pct": -10, "upper_pct": 15},
        "scope": "three stand-in cost estimates",
        "source": "synthetic evidence",
        "cost_basis": "2024 USD",
        "calendar_basis": "annual fixed-price case",
        "maturity": "synthetic design stage",
        "evidence": "test fixture only",
        "applicability": {
            "search_id": nominal_search_id(),
            "register_sha256": hashlib.sha256(
                canonical_json(json.loads(REG.read_bytes()))
            ).hexdigest(),
            "currency": "USD",
            "cost_year": 2024,
            "scope": "three stand-in cost estimates",
            "cost_basis": "2024 USD",
            "calendar_basis": "annual fixed-price case",
            "maturity": "synthetic design stage",
            "cost_scope": "capital",
            "source": "synthetic estimate sheet naming the search and cost basis",
        },
    }


@pytest.fixture
def reported(tmp_path):
    register = json.loads(REG.read_bytes())
    nom = [(100, 90, 4, 100), (100, 94, 3, 104), (100, 91, 0, 101)]
    alt = [(100, 94, 4, 104), (100, 90, 3, 100), (100, 91, 0, 101)]
    env = subjects(nom)
    for point in env[0]:
        point["derived"]["annualization"] = {
            "interest_rate": 0.0,
            "n_life": 10,
            "crf": 0.1,
            "cost_year": 2024,
        }
        idx = point["eval_id"]
        env[2][f"pareto/point_{idx}.json"] = hashlib.sha256(
            canonical_json(point)
        ).hexdigest()
    definition = native(register)
    for idx, values in enumerate(alt, 1):
        store_native(tmp_path, register, env, definition, idx, values)
    report = w9.scenario_report(
        **args(
            env,
            register,
            tmp_path,
            ideal=[100, 80, 0],
            nadir=[100, 100, 20],
            weights=[0, 1, 0],
            estimate_basis=estimate(),
        )
    )
    variant = variant_result(report, definition)
    assert [row["eval_id"] for row in report["cohort"]] == [1, 2, 3]
    assert all(row["comparison_eligible"] for row in variant["cells"]), [
        (c["outcome"], c["reason"], c.get("comparison_basis_sha256"))
        for c in variant["cells"]
    ]
    return report, variant


def study_for(report, variant, *, half_width):
    inputs = {
        "shared_quote": {
            "source": "stand-in common contracted quote",
            "scope": "common",
            "unit": "MUSD/y",
            "bounds": [0, 0],
        },
        "third_charge": {
            "source": "stand-in alternative charges",
            "scope": "design_specific",
            "unit": "MUSD/y",
            "eval_ids": [3],
            "bounds": [-half_width, half_width],
        },
    }
    offsets = (
        {"reference": 0, "low": -half_width, "high": half_width}
        if half_width
        else {"reference": 0}
    )
    responses = {}
    for name, offset in offsets.items():
        region = {
            "source": "synthetic measured-cost table for " + name,
            "input_ranges": {"shared_quote": [0, 0], "third_charge": [offset, offset]},
            "metric_sources": {
                w9.OBJECTIVES[0]: {
                    "source": "priced stand-in assets",
                    "inputs": [],
                    "invariance_evidence": "input adjustment affects only OpEx",
                },
                w9.OBJECTIVES[1]: {
                    "source": "documented annual charge",
                    "inputs": list(inputs),
                },
                w9.OBJECTIVES[2]: {
                    "source": "separate emissions inventory",
                    "inputs": [],
                    "invariance_evidence": "monetary adjustment only",
                },
            },
            "nominal": {},
            "alternative": {},
        }
        for side, rows, metric_key in (
            ("nominal", report["cohort"], "nominal"),
            ("alternative", variant["cells"], "values"),
        ):
            for row in rows:
                idx = row["eval_id"]
                raw = row[metric_key]
                region[side][str(idx)] = {}
                for k in w9.OBJECTIVES:
                    val = raw[k] + (offset if idx == 3 and k == w9.OBJECTIVES[1] else 0)
                    region[side][str(idx)][k] = [val, val]
        responses[name] = region
    return {
        "basis_sha256": materiality_basis(report, variant),
        "capital_exposure": {
            "estimate_sha256": hashlib.sha256(
                canonical_json(report.get("estimate_basis"))
            ).hexdigest(),
            "source": "synthetic common equipment contract with no unpriced subject-specific capital",
            "subjects": {
                side: {
                    str(row["eval_id"]): {
                        "method": "common_additive",
                        "component": "same fixed-price equipment",
                        "basis_MUSD": row[key][w9.OBJECTIVES[0]],
                        "residual_MUSD": 0.0,
                        "source": "audited synthetic equipment schedule",
                    }
                    for row in rows
                }
                for side, rows, key in (
                    ("nominal", report["cohort"], "nominal"),
                    ("alternative", variant["cells"], "values"),
                )
            },
        },
        "units": w9.UNITS,
        "domain": {
            "kind": "finite_exhaustive",
            "source": "test contract schedules all tariffs",
            "coverage": "the three charges are the full list of admitted values",
            "pairing": "each design keeps the same quote and C keeps its charge in both periods",
            "settings": list(offsets),
            "support": {
                "kind": "finite_exhaustive",
                "relation": "independent",
                "source": "separate original tariff schedule",
                "values": {
                    "shared_quote": [0],
                    "third_charge": sorted(set(offsets.values())),
                },
            },
            "inputs": inputs,
        },
        "responses": responses,
        "reference": "reference",
    }


def continuous(study):
    study["domain"]["kind"] = "certified_cover"
    study["domain"]["support"] = {
        "kind": "certified_cover",
        "relation": "independent",
        "source": "independently sourced continuous ranges of the declared charges",
    }


def reduce(report, variant, study):
    raw = canonical_json(study)
    return variant_materiality(
        report,
        variant,
        study_bytes=raw,
        expected_study_sha256=hashlib.sha256(raw).hexdigest(),
    )


def tac_pair(result):
    return next(
        row
        for row in result["pairs"]
        if row["pair"] == [1, 2] and row["metric"] == w9.TAC
    )


def test_pair_reversal_does_not_establish_full_cohort_choice(reported):
    report, variant = reported
    result = reduce(report, variant, study_for(report, variant, half_width=3))
    pair = tac_pair(result)
    assert pair["status"] == "robust_reversal"
    assert pair["interval"] == {"nominal": [-4, -4], "alternative": [4, 4]}
    for selection in result["selections"].values():
        assert selection["status"] == "unresolved"
        assert selection["plausible_ids"] == {"nominal": [1, 3], "alternative": [2, 3]}
        assert selection["winner_sets"] == {
            "nominal": [[1], [3]],
            "alternative": [[2], [3]],
        }
        assert {"setting": "low", "nominal": [3], "alternative": [3]} in selection[
            "by_setting"
        ]
        assert selection["entering_ids"] == selection["leaving_ids"] == []


def test_cohort_change_when_both_full_winner_sets_are_supported(reported):
    report, variant = reported
    result = reduce(report, variant, study_for(report, variant, half_width=0))
    for selection in result["selections"].values():
        assert selection["status"] == "robust_change"
        assert selection["entering_ids"] == [2]
        assert selection["leaving_ids"] == [1]
        assert selection["missing"] == []


def test_no_study_no_class_emits_observed_bands_and_dispositions(reported):
    report, variant = reported
    del report["estimate_basis"]
    sources = deepcopy(variant["bands"])
    result = variant_materiality(report, variant)
    assert result["testability"]["status"] == "testable"
    assert tac_pair(result)["observed"] == {"nominal": -4, "alternative": 4}
    assert tac_pair(result)["status"] == "unresolved"
    assert "estimate class" in result["selections"]["tac"]["missing"]
    assert "estimate accuracy band (%)" in result["selections"]["tac"]["missing"]
    assert variant["bands"] == sources
    undefined = [
        v
        for v in report["variants"]
        if v["entry_id"].endswith(("condenser_temperature", "reactor_type"))
    ]
    assert len(undefined) == 5
    for missing in undefined:
        out = variant_materiality(report, missing)
        assert out["testability"]["status"] == "not_testable"
        assert out["selections"]["recommended"]["status"] == "not_testable"
    unmeasured = next(
        v
        for v in report["variants"]
        if v["recognized"] and v["entry_id"].endswith("property_package")
    )
    out = variant_materiality(report, unmeasured)
    assert out["testability"]["status"] == "testable"
    assert out["selections"]["tac"]["status"] == "unresolved"


def test_missing_cost_basis_withholds_economics_separately_from_emissions(reported):
    report, variant = reported
    del report["estimate_basis"]["accuracy_bounds"]
    study = study_for(report, variant, half_width=0)
    result = reduce(report, variant, study)
    assert result["selections"]["recommended"]["status"] == "unresolved"
    assert tac_pair(result)["status"] == "unresolved"
    emissions = next(
        p
        for p in result["pairs"]
        if p["pair"] == [1, 2] and p["metric"] == w9.OBJECTIVES[2]
    )
    assert emissions["status"] == "no_robust_reversal"


def test_missing_third_response_keeps_supported_pair_only(reported):
    report, variant = reported
    study = study_for(report, variant, half_width=0)
    del study["responses"]["reference"]["alternative"]["3"]
    result = reduce(report, variant, study)
    assert tac_pair(result)["status"] == "robust_reversal"
    assert result["selections"]["tac"]["status"] == "unresolved"
    assert 3 in result["selections"]["tac"]["affected_ids"]


def test_tie_can_change_the_conclusion(reported):
    report, variant = reported
    result = reduce(report, variant, study_for(report, variant, half_width=1))
    selection = result["selections"]["tac"]
    assert [1, 3] in selection["winner_sets"]["nominal"]
    assert [2, 3] in selection["winner_sets"]["alternative"]
    # C ties in both periods of that setting. A always leaves and B always enters.
    assert selection["status"] == "robust_change"
    assert selection["entering_ids"] == [2] and selection["leaving_ids"] == [1]


@pytest.mark.parametrize(
    "bad",
    [
        "inventory",
        "frame",
        "roster",
        "sample",
        "source",
        "anchor",
        "study_unit",
        "other_case",
    ],
)
def test_wrong_or_insufficient_evidence_never_promotes_a_full_change(reported, bad):
    report, variant = reported
    study = study_for(report, variant, half_width=3)
    if bad == "inventory":
        result = variant_materiality(
            report,
            variant,
            study_bytes=canonical_json(study),
            expected_study_sha256="0" * 64,
        )
    else:
        if bad == "frame":
            report["frame"]["weights"][w9.OBJECTIVES[0]] = 9
        elif bad == "roster":
            del study["responses"]["low"]
        elif bad == "sample":
            study["domain"]["kind"] = "certified_cover"
        elif bad == "source":
            for v in study["responses"].values():
                del v["metric_sources"][w9.OBJECTIVES[1]]["source"]
        elif bad == "anchor":
            study["responses"]["reference"]["alternative"]["2"][w9.OBJECTIVES[0]] = [
                7,
                7,
            ]
        elif bad == "study_unit":
            study["units"] = {**study["units"], w9.TAC: "EUR/y"}
        elif bad == "other_case":
            report["cohort"][1]["case_sha256"] = "a" * 64
            study["basis_sha256"] = materiality_basis(report, variant)
        result = reduce(report, variant, study)
    assert result["selections"]["tac"]["status"] == "unresolved"
    assert result["selections"]["tac"]["missing"]


def test_certified_joint_envelope_supports_only_the_separations_it_proves(reported):
    report, variant = reported
    study = study_for(report, variant, half_width=3)
    continuous(study)
    study["domain"]["settings"] = ["reference"]
    region = study["responses"]["reference"]
    study["responses"] = {"reference": region}
    region["input_ranges"]["third_charge"] = [-3, 3]
    for side in ("nominal", "alternative"):
        region[side]["3"][w9.OBJECTIVES[1]] = [88, 94]
    result = reduce(report, variant, study)
    assert tac_pair(result)["status"] == "robust_reversal"
    assert result["selections"]["tac"]["status"] == "unresolved"
    assert result["selections"]["tac"]["plausible_ids"] == {
        "nominal": [1, 3],
        "alternative": [2, 3],
    }


def test_unsupported_emissions_have_independent_visibility(reported):
    report, variant = reported
    study = study_for(report, variant, half_width=0)
    for r in study["responses"].values():
        del r["metric_sources"][w9.OBJECTIVES[2]]
    out = reduce(report, variant, study)
    assert out["selections"]["tac"]["status"] == "robust_change"
    assert (
        out["selections"]["recommended"]["status"] == "robust_change"
    )  # zero carbon weight
    emission = next(p for p in out["pairs"] if p["metric"] == w9.OBJECTIVES[2])
    assert emission["status"] == "unresolved"


def test_observed_pair_stays_available_when_third_subject_evidence_is_missing(reported):
    report, variant = reported
    third = variant["cells"][2]
    third.update(
        outcome="unassessed",
        attempts=[],
        comparison_eligible=False,
        reason="missing assessment",
    )
    study = study_for(report, variant, half_width=0)
    result = reduce(report, variant, study)
    assert tac_pair(result)["status"] == "robust_reversal"
    assert result["selections"]["tac"]["status"] == "unresolved"
    assert result["selections"]["tac"]["affected_ids"] == [3]


def test_unknown_or_changed_register_statement_never_inherits_missing_physics_label(
    reported,
):
    report, _ = reported
    register = deepcopy(report["custody"]["register"])
    entry = next(
        item for item in register["entries"] if item["id"].endswith("reactor_type")
    )
    entry["alternatives"][0]["statement"] += " changed scope"
    report = w9.scenario_report(
        points=[],
        recommended_ids=[],
        tac_minimal_ids=[],
        ideal=[],
        nadir=[],
        weights=[],
        register=register,
    )
    changed = next(v for v in report["variants"] if v["entry_id"] == entry["id"])
    out = variant_materiality(report, changed)
    assert out["testability"]["status"] == "unassessed"
    assert out["selections"]["recommended"]["status"] == "unresolved"


def test_incompatible_paired_bounds_fail_even_if_another_setting_covers_the_gap(
    reported,
):
    report, variant = reported
    study = study_for(report, variant, half_width=3)
    continuous(study)
    both = study["responses"]["reference"]
    both["input_ranges"]["third_charge"] = [-3, 3]
    both["nominal"]["1"][w9.OBJECTIVES[1]] = [88, 92]
    both["paired_bounds"] = [
        {
            "pair": [1, 2],
            "metric": w9.TAC,
            "unit": "MUSD/y",
            "source": "inconsistent test certificate",
            "nominal": [-6, -5],
            "alternative": [4, 4],
        }
    ]
    result = reduce(report, variant, study)
    assert tac_pair(result)["status"] == "unresolved"
    assert any(
        "reference bound excludes" in reason for reason in tac_pair(result)["missing"]
    )


def test_conflicting_authenticated_anchor_cannot_be_promoted(reported):
    report, variant = reported
    report["frame"]["recommended"] = [2]
    study = study_for(report, variant, half_width=0)
    result = reduce(report, variant, study)
    assert result["selections"]["recommended"]["status"] == "unresolved"
    assert result["selections"]["tac"]["status"] == "robust_change"


def test_qualified_pair_bounds_cover_a_joint_tariff_without_reassuming_independence(
    reported,
):
    report, variant = reported
    study = study_for(report, variant, half_width=0)
    continuous(study)
    region = study["responses"]["reference"]
    study["domain"]["inputs"]["shared_quote"]["bounds"] = [-2, 2]
    region["input_ranges"]["shared_quote"] = [-2, 2]
    for side in ("nominal", "alternative"):
        for row in region[side].values():
            amount = row[w9.OBJECTIVES[1]][0]
            row[w9.OBJECTIVES[1]] = [amount - 2, amount + 2]
    region["paired_bounds"] = [
        {
            "pair": [1, 2],
            "metric": w9.TAC,
            "unit": "MUSD/y",
            "source": "the same signed tariff enters both subjects",
            "nominal": [-4, -4],
            "alternative": [4, 4],
        }
    ]
    result = reduce(report, variant, study)
    assert tac_pair(result)["status"] == "robust_reversal"
    assert tac_pair(result)["interval"] == {"nominal": [-4, -4], "alternative": [4, 4]}
    assert result["selections"]["tac"]["status"] == "unresolved"


def test_common_charge_with_pair_evidence_for_every_candidate(reported):
    report, variant = reported
    study = study_for(report, variant, half_width=0)
    continuous(study)
    region = study["responses"]["reference"]
    region["paired_bounds"] = []
    study["domain"]["inputs"]["shared_quote"]["bounds"] = [-5, 5]
    region["input_ranges"]["shared_quote"] = [-5, 5]
    for a, b in ((1, 2), (1, 3), (2, 3)):
        signed = {}
        for side in ("nominal", "alternative"):
            vals = region[side]
            difference = (
                vals[str(a)][w9.OBJECTIVES[1]][0] - vals[str(b)][w9.OBJECTIVES[1]][0]
            )
            signed[side] = [difference, difference]
        region["paired_bounds"].append(
            {
                "pair": [a, b],
                "metric": w9.TAC,
                "unit": "MUSD/y",
                "source": "test invoice shows exactly the same tariff for all three subjects",
                **signed,
            }
        )
        region["paired_bounds"].append(
            {**region["paired_bounds"][-1], "metric": w9.OBJECTIVES[1]}
        )
    for side in ("nominal", "alternative"):
        for row in region[side].values():
            val = row[w9.OBJECTIVES[1]][0]
            row[w9.OBJECTIVES[1]] = [val - 5, val + 5]
    out = reduce(report, variant, study)
    assert out["selections"]["tac"]["status"] == "robust_change"
    assert out["selections"]["tac"]["entering_ids"] == [2]
    assert out["selections"]["tac"]["leaving_ids"] == [1]
    assert out["selections"]["recommended"]["status"] == "robust_change"
    assert out["evidence"]["domain"]["pairing"] == study["domain"]["pairing"]
    assert (
        out["evidence"]["settings"]["reference"]["paired_bounds"]
        == region["paired_bounds"]
    )


def test_untrusted_study_or_missing_estimate_class_does_not_change_existing_receipts(
    reported,
):
    report, variant = reported
    initial = canonical_json(report)
    study = study_for(report, variant, half_width=0)
    result = variant_materiality(report, variant, study_bytes=canonical_json(study))
    assert result["selections"]["tac"]["status"] == "unresolved"
    assert result["study_sha256"] is None and result["evidence"] is None
    assert canonical_json(report) == initial


def test_scope_of_third_candidate_charge_cannot_move_first_two(reported):
    report, v = reported
    study = study_for(report, v, half_width=3)
    for key in ("low", "high"):
        wrong = study["responses"][key]["nominal"]["1"][w9.OBJECTIVES[1]][0] - 1
        study["responses"][key]["nominal"]["1"][w9.OBJECTIVES[1]] = [wrong, wrong]
    out = reduce(report, v, study)
    assert tac_pair(out)["status"] == "unresolved"
    assert out["selections"]["recommended"]["status"] == "unresolved"


def test_independently_variable_inputs_cannot_use_only_diagonal_rows(reported):
    report, v = reported
    study = study_for(report, v, half_width=3)
    d = study["domain"]
    d["inputs"]["shared_quote"]["bounds"] = [-3, 3]
    d["support"]["values"]["shared_quote"] = [-3, 0, 3]
    for name, val in (("low", -3), ("reference", 0), ("high", 3)):
        study["responses"][name]["input_ranges"]["shared_quote"] = [val, val]
        for side in ("nominal", "alternative"):
            study["responses"][name][side]["3"][w9.OBJECTIVES[1]] = [91, 91]
    out = reduce(report, v, study)
    assert out["selections"]["tac"]["status"] == "unresolved"
    assert any("joint" in why for why in out["selections"]["tac"]["missing"])


def test_contradictory_reverse_signed_gap_is_not_ignored(reported):
    report, v = reported
    study = study_for(report, v, half_width=0)
    study["responses"]["reference"]["paired_bounds"] = [
        {
            "pair": [2, 1],
            "metric": w9.TAC,
            "unit": "MUSD/y",
            "source": "case under test",
            "nominal": [-4, -4],
            "alternative": [4, 4],
        }
    ]
    out = reduce(report, v, study)
    assert tac_pair(out)["status"] == "unresolved"
    assert out["selections"]["tac"]["status"] == "unresolved"


@pytest.mark.parametrize(
    "mutation",
    [
        "foreign_search",
        "foreign_currency",
        "foreign_year",
        "scope",
        "calendar",
        "class_alias",
        "band_alias",
        "contradictory_text",
        "missing_exposure",
        "unaccounted_residual",
    ],
)
def test_estimate_and_exposure_must_actually_apply(reported, mutation):
    report, v = reported
    estimate_data = report["estimate_basis"]
    if mutation == "foreign_search":
        estimate_data["applicability"]["search_id"] = "other study"
    elif mutation == "foreign_currency":
        estimate_data["applicability"]["currency"] = "GBP"
    elif mutation == "foreign_year":
        estimate_data["applicability"]["cost_year"] = 2010
    elif mutation == "scope":
        estimate_data["scope"] = "unrelated industrial project"
    elif mutation == "calendar":
        estimate_data["calendar_basis"] = "2010 GBP from another project"
    elif mutation == "contradictory_text":
        estimate_data["applicability"]["cost_basis"] = estimate_data["cost_basis"] = (
            "2010 GBP"
        )
    elif mutation == "class_alias":
        estimate_data["class"] = "different class"
    elif mutation == "band_alias":
        estimate_data["lower_pct"] = -20
    study = study_for(report, v, half_width=0)
    if mutation == "missing_exposure":
        del study["capital_exposure"]
    if mutation == "unaccounted_residual":
        study["capital_exposure"]["subjects"]["nominal"]["1"]["residual_MUSD"] = 20
    out = reduce(report, v, study)
    assert tac_pair(out)["status"] == "unresolved"
    assert out["selections"]["tac"]["status"] == "unresolved"
    if mutation in ("missing_exposure", "unaccounted_residual"):
        assert (
            out["selections"]["recommended"]["status"] == "robust_change"
        )  # OpEx only


def test_contradictory_discarded_emissions_does_not_alter_cost_claim(reported):
    report, v = reported
    study = study_for(report, v, half_width=0)
    study["responses"]["reference"]["nominal"]["3"][w9.OBJECTIVES[2]] = [17, 17]
    out = reduce(report, v, study)
    assert out["selections"]["tac"]["status"] == "robust_change"
    assert out["selections"]["recommended"]["status"] == "robust_change"
    pair = next(
        p
        for p in out["pairs"]
        if p["metric"] == w9.OBJECTIVES[2] and p["pair"] == [1, 3]
    )
    assert pair["status"] == "unresolved"


def test_joint_support_has_its_own_complete_coupled_roster(reported):
    report, variant = reported
    study = study_for(report, variant, half_width=0.25)
    inputs = study["domain"]["inputs"]
    inputs["shared_quote"]["bounds"] = [-0.25, 0.25]
    roster = []
    for row in study["responses"].values():
        value = row["input_ranges"]["third_charge"][0]
        row["input_ranges"]["shared_quote"] = [value, value]
        roster.append({"shared_quote": value, "third_charge": value})
    study["domain"]["support"] = {
        "kind": "finite_exhaustive",
        "relation": "coupled",
        "source": "separate contract permits these three joint price pairs",
        "joint_values": roster,
    }
    assert (
        reduce(report, variant, study)["selections"]["tac"]["status"] == "robust_change"
    )
    roster.append({"shared_quote": -0.25, "third_charge": +0.25})
    out = reduce(report, variant, study)
    assert out["selections"]["tac"]["status"] == "unresolved"
    assert any(
        "combination" in reason for reason in out["selections"]["tac"]["missing"]
    )


@pytest.mark.parametrize("case", ["complete_partition", "uncovered", "contradiction"])
def test_continuous_certificates_and_contained_measured_points(reported, case):
    report, variant = reported
    study = study_for(report, variant, half_width=0.25)
    continuous(study)
    for name, span in (("low", [-0.25, 0]), ("high", [0, 0.25])):
        entry = study["responses"][name]
        entry["input_ranges"]["third_charge"] = span
        for side in ("nominal", "alternative"):
            entry[side]["3"][w9.OBJECTIVES[1]] = [91 + s for s in span]
    if case == "uncovered":
        study["responses"]["low"]["input_ranges"]["third_charge"] = [-0.25, -0.125]
    if case == "contradiction":
        # A certified interval claims C >= 91.125 even at the measured reference, C=91.
        for side in ("nominal", "alternative"):
            study["responses"]["high"][side]["3"][w9.OBJECTIVES[1]] = [91.125, 91.25]
    out = reduce(report, variant, study)
    expected = "robust_change" if case == "complete_partition" else "unresolved"
    assert out["selections"]["tac"]["status"] == expected
    assert out["selections"]["recommended"]["status"] == expected
    if case == "contradiction":
        assert tac_pair(out)["status"] == "robust_reversal"
        assert out["selections"]["tac"]["affected_ids"] == [3]
        assert any("overlapping" in s for s in out["selections"]["tac"]["missing"])


@pytest.mark.parametrize("case", ["equivalent", "conflicting"])
def test_reverse_and_forward_gap_assertions_are_reconciled(reported, case):
    report, variant = reported
    study = study_for(report, variant, half_width=0)
    forward = {
        "pair": [1, 2],
        "metric": w9.TAC,
        "unit": "MUSD/y",
        "source": "paired cost comparison",
        "nominal": [-4, -4],
        "alternative": [4, 4],
    }
    reverse = {**forward, "pair": [2, 1], "nominal": [4, 4], "alternative": [-4, -4]}
    if case == "conflicting":
        reverse["nominal"] = [3, 3]
    study["responses"]["reference"]["paired_bounds"] = [forward, reverse]
    out = reduce(report, variant, study)
    expected = "robust_reversal" if case == "equivalent" else "unresolved"
    assert tac_pair(out)["status"] == expected


def test_separate_capital_components_can_reverse_a_one_million_gap(reported):
    report, variant = reported
    study = study_for(report, variant, half_width=0)
    exposure = study["capital_exposure"]["subjects"]
    for side in ("nominal", "alternative"):
        exposure[side]["3"]["component"] = "separate equipment with unknown correlation"
    out = reduce(report, variant, study)
    assert tac_pair(out)["status"] == "robust_reversal"
    found = next(
        r for r in out["pairs"] if r["metric"] == w9.TAC and r["pair"] == [1, 3]
    )
    assert found["interval"]["nominal"] == [-3.5, 1.5]
    assert out["selections"]["tac"]["status"] == "unresolved"
    assert 3 in out["selections"]["tac"]["plausible_ids"]["nominal"]
    assert (
        out["selections"]["recommended"]["status"] == "robust_change"
    )  # only OpEx has positive weight


@pytest.mark.parametrize(
    "method",
    ["modeled", "false_fixed", "documented_exclusion", "unsupported_exclusion"],
)
def test_full_class_band_must_be_propagated_or_qualified(reported, method):
    report, variant = reported
    capital = w9.OBJECTIVES[0]
    subject_rows = {r["eval_id"]: r for r in report["cohort"]}
    if method == "documented_exclusion":
        report["estimate_basis"]["exclusions"] = [
            {
                "case_sha256": row["case_sha256"],
                "period": side,
                "basis_MUSD": 100,
                "variant_key": variant["key"],
                "assessment_sha256": next(
                    c["attempts"][0]["assessment_sha256"]
                    for c in variant["cells"]
                    if c["eval_id"] == row["eval_id"]
                ),
                "source": "separate signed estimate exclusion",
                "reason": "fixed-quote equipment explicitly exempt from class range",
            }
            for row in subject_rows.values()
            for side in ("nominal", "alternative")
        ]
    study = study_for(report, variant, half_width=0)
    exposure = study["capital_exposure"]["subjects"]
    region = study["responses"]["reference"]
    if method in ("modeled", "false_fixed"):
        continuous(study)
        study["domain"]["inputs"]["class_factor"] = {
            "scope": "common",
            "unit": "%",
            "source": "original class-band cost model",
            "bounds": [-10, 15],
        }
        region["input_ranges"]["class_factor"] = [-10, 15]
        region["metric_sources"][capital] = {
            "inputs": ["class_factor"],
            "source": "priced estimate propagated at all admissible class factors",
        }
    for side in ("nominal", "alternative"):
        for idx in subject_rows:
            item = exposure[side][str(idx)]
            if method in ("modeled", "false_fixed"):
                item.update(
                    method="included",
                    input="class_factor",
                    baseline_by_setting_MUSD={"reference": 100},
                )
                if method == "modeled":
                    region[side][str(idx)][capital] = [90, 115]
            else:
                item.update(
                    method="excluded", source="separate signed estimate exclusion"
                )
    out = reduce(report, variant, study)
    if method in ("modeled", "documented_exclusion"):
        assert tac_pair(out)["status"] == "robust_reversal"
        assert not any(
            "capital exposure" in s for s in out["selections"]["tac"]["missing"]
        )
    else:
        assert tac_pair(out)["status"] == "unresolved"
        assert out["selections"]["tac"]["status"] == "unresolved"
        assert any("capital exposure" in s for s in out["selections"]["tac"]["missing"])


@pytest.mark.parametrize(
    "case", ["cancel_class", "coupled_class_draws", "priced_equipment"]
)
def test_zero_class_base_depends_only_on_sourced_nonclass_inputs(reported, case):
    report, variant = reported
    percentages = [-10, 0, 15]
    report["estimate_basis"]["admissible_class_percentages"] = percentages
    study = study_for(report, variant, half_width=0)
    capital = w9.OBJECTIVES[0]
    domain = study["domain"]
    draws = {"class_ab": [1, 2], "class_c": [3]}
    for key, subjects_ in draws.items():
        domain["inputs"][key] = {
            "scope": "common" if case == "coupled_class_draws" else "design_specific",
            "eval_ids": subjects_,
            "unit": "%",
            "bounds": [-10, 15],
            "source": "independent synthetic class schedule",
        }
        domain["support"]["values"][key] = percentages
    domain["inputs"]["equipment"] = {
        "scope": "common",
        "unit": "MUSD",
        "bounds": [0, 10],
        "source": "separate priced equipment options on the synthetic estimate",
    }
    domain["support"]["values"]["equipment"] = [0, 10]
    template = study["responses"].pop("reference")
    template["metric_sources"][capital] = {
        "inputs": [*draws, "equipment"],
        "source": "priced equipment at zero class plus the applicable class draw",
    }
    exposures = study["capital_exposure"]["subjects"]
    for side in ("nominal", "alternative"):
        for idx, row in exposures[side].items():
            row.update(
                method="included",
                input="class_c" if idx == "3" else "class_ab",
                baseline_by_setting_MUSD={},
            )
    for ab, c, equipment in product(percentages, percentages, [0, 10]):
        if case == "coupled_class_draws" and (ab, c) not in {
            (-10, 15),
            (0, 0),
            (15, -10),
        }:
            continue
        name = (
            "reference" if (ab, c, equipment) == (0, 0, 0) else f"{ab}/{c}/{equipment}"
        )
        region = deepcopy(template)
        study["responses"][name] = region
        for key, val in (("class_ab", ab), ("class_c", c), ("equipment", equipment)):
            region["input_ranges"][key] = [val, val]
        for side in ("nominal", "alternative"):
            for idx, row in exposures[side].items():
                multiplier = 1 + (c if idx == "3" else ab) / 100
                # This falsified baseline offsets its own class draw even at a fixed quote.
                base = (
                    100 + equipment
                    if case == "priced_equipment"
                    else (100 + equipment) / multiplier
                )
                row["baseline_by_setting_MUSD"][name] = base
                adjusted = base * multiplier
                region[side][idx][capital] = [adjusted, adjusted]
    domain["settings"] = list(study["responses"])
    if case == "coupled_class_draws":
        domain["support"] = {
            "kind": "finite_exhaustive",
            "relation": "coupled",
            "source": "synthetic paired class roster with independent equipment quotes",
            "joint_values": [
                {key: bounds[0] for key, bounds in response["input_ranges"].items()}
                for response in study["responses"].values()
            ],
        }
    out = reduce(report, variant, study)
    tac = out["selections"]["tac"]
    assert tac["status"] == "unresolved"
    assert out["selections"]["recommended"]["status"] == "robust_change"  # OpEx alone
    if case != "priced_equipment":
        assert tac_pair(out)["status"] == "unresolved"
        assert any("zero-class base" in item for item in tac["missing"])
    else:
        assert {"setting": "15/-10/0", "nominal": [3], "alternative": [3]} in tac[
            "by_setting"
        ]
        assert {"setting": "reference", "nominal": [1], "alternative": [2]} in tac[
            "by_setting"
        ]
        assert tac_pair(out)["status"] == "robust_reversal"
        assert not any("capital exposure" in item for item in tac["missing"])


def test_study_identity_survives_relocation_and_binds_every_assessment_pin(reported):
    report, variant = reported
    original = materiality_basis(report, variant)
    attempt = variant["cells"][0]["attempts"][0]
    attempt["file"] = "w9/objects/" + attempt["sha256"] + ".json"
    assert materiality_basis(report, variant) == original
    attempt["sha256"] = "f" * 64
    assert materiality_basis(report, variant) != original


def test_conflicting_third_subject_exposure_stays_local_to_affected_pairs(reported):
    report, variant = reported
    study = study_for(report, variant, half_width=0)
    del study["capital_exposure"]["subjects"]["nominal"]["3"]
    result = reduce(report, variant, study)
    assert tac_pair(result)["status"] == "robust_reversal"
    assert result["selections"]["tac"]["affected_ids"] == [3]
    assert result["selections"]["tac"]["status"] == "unresolved"
    assert result["selections"]["recommended"]["status"] == "robust_change"


def test_common_capital_can_change_a_multiobjective_recommendation_despite_pair_cancellation(
    reported,
):
    report, variant = reported
    capital, operating, _ = w9.OBJECTIVES
    # Fixed nominal F1 frame. Above 102 MUSD, a common class charge makes the three
    # normalized CapEx coordinates dominate their separate operating-cost scores.
    report["frame"]["weights"] = {**report["frame"]["weights"], capital: 1}
    report["frame"]["ideal"][capital] = 100
    report["frame"]["nadir"][capital] = 102
    assert report["frame"]["weights"][operating] == 1
    study = study_for(report, variant, half_width=0)
    result = reduce(report, variant, study)
    assert tac_pair(result)["interval"] == {"nominal": [-4, -4], "alternative": [4, 4]}
    assert result["selections"]["tac"]["status"] == "robust_change"
    assert result["selections"]["recommended"]["status"] == "unresolved"
    assert 3 in result["selections"]["recommended"]["plausible_ids"]["alternative"]
