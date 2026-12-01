"""Offline F2 integration from E1-format observations, real F1 and an inert case save."""

from __future__ import annotations

import copy
import csv
import hashlib
import io
import json
import os
from dataclasses import replace
from pathlib import Path

import pytest

from sketch2sim.optim import nominal_report as f2
from sketch2sim.optim import pareto_delivery as f1_delivery
from sketch2sim.optim.engine.record import SearchRecord
from sketch2sim.optim.evaluator import Ledger
from sketch2sim.optim.settings import load_settings, settings_sha256

from .fake_hysys import no_real_hysys  # noqa: F401
from .test_scenario_materiality import reported as materiality_example  # noqa: F401

FIX = Path(__file__).parent / "fixtures" / "cs4_inputs"
BASE = "bc-report-standin"
MANIFEST = "3" * 64


class ReportSearch:
    """States, priors and synthetic saved cases occupy only this test's temporary folder."""

    def __init__(
        self,
        root,
        settings,
        nfront,
        pre_phase=False,
        *,
        legacy=False,
        economics=True,
        transform=None,
        manifest=None,
        register=None,
    ):
        self.basis = json.loads((FIX / "design_basis.json").read_text(encoding="utf-8"))
        self.register = json.loads(
            (FIX / "modelling_register.json").read_text(encoding="utf-8")
        )
        self.register["entries"][0]["reference_gap"] = {
            "quantity": "fixture duty",
            "model": "9 kW",
            "reference": "11 kW",
            "label": "unexplained",
        }
        if register is not None:
            self.register = copy.deepcopy(register)
        with pytest.MonkeyPatch.context() as patch:
            patch.setenv("TORCH_EXTENSIONS_DIR", str(root / "torch_extensions"))
            from . import test_pareto_verification as producer
            from .test_pareto_verification import produced_nominal

            if manifest is not None:
                from sketch2sim.optim.spec_manifest import manifest_sha256

                patch.setattr(producer, "SHA", manifest_sha256(manifest))

            original_append = Ledger.append

            def measured_append(ledger, row):
                if (
                    row.get("origin") == "verify"
                    and row.get("gate", {}).get("status") == "ok"
                ):
                    row = copy.deepcopy(row)
                    capex = row["metrics"]["capex_MUSD"]
                    factor = settings["economics"]["contingency_fee_factor"]["value"]
                    row["e2_breakdown"] = {
                        "capex_by_unit_MUSD": {
                            "R": {
                                "bare_module": capex / factor,
                                "base_bare_module": capex / (2 * factor),
                            }
                        },
                        "prices_used": ["prices.toluene"],
                    }
                    if economics:
                        net = row["metrics"]["opex_MUSD_y"]
                        credit = max(1.0, 1.0 - net)
                        debit = net + credit
                        row["e2_breakdown"].update(
                            co2e_kg_h={
                                "scope1_fired": 10.3,
                                "scope1_steam": 20.4,
                                "scope2": 30.5,
                                "process": 0.0,
                                "purge_combustion": 90.8,
                            },
                            utility_cost_by_unit_MUSD_y={"T-101": debit / 4},
                            raw_material_cost_MUSD_y={"Toluene feed": 3 * debit / 4},
                            credit_MUSD_y={"Purge fuel": credit},
                        )
                        row["e2_flags"] = {
                            "co2e_kg_t": [
                                "process CO2: 0, no CO2 among the components"
                            ],
                            "purge_combustion": [
                                "Conditional complete oxidation of the stand-in purge; excluded from the objective."
                            ],
                        }
                    row.setdefault("raw", {})
                if transform is not None:
                    row = copy.deepcopy(row)
                    transform(row)
                return original_append(ledger, row)

            patch.setattr(Ledger, "append", measured_append)
            options = {"budget": 1} if pre_phase else {}
            generated = produced_nominal(
                root, patch, frozen_settings=settings, feasible=nfront, **options
            )
            self.variables, self.folder, self.settings = (
                generated.variables,
                generated.folder,
                generated.settings,
            )
            self.identity, self.rec, self.ledger = (
                generated.search_identity,
                generated.record,
                generated.ledger,
            )
            for fname, data in (
                ("design_basis.json", self.basis),
                ("modelling_register.json", self.register),
            ):
                (self.folder.parent.parent / fname).write_text(
                    json.dumps(data), encoding="utf-8"
                )
            if legacy:
                record = SearchRecord(self.folder)
                raw = {
                    k: v
                    for k, v in record.data.items()
                    if k not in self.identity.as_dict()
                }
                (self.folder / "search.json").write_text(
                    json.dumps(raw), encoding="utf-8"
                )
                generated.record = SearchRecord(self.folder)
            self.verification = generated.run()
            self.delivery = f1_delivery.write_front(
                self.folder, self.verification, self.settings
            )

    def render(self, **kwargs):
        return f2.write_report(
            self.folder,
            self.verification,
            self.delivery,
            settings=self.settings,
            design_basis=kwargs.pop("design_basis", self.basis),
            register=kwargs.pop("register", self.register),
            variables=self.variables,
            spec_edits=[{"edit": "adjusted tray location"}],
            unused_answers=["feed answer never used"],
            **kwargs,
        )


@pytest.fixture
def frozen(cs4_workbook):
    settings = load_settings(cs4_workbook).data
    settings["sha256"] = settings_sha256(settings)
    return settings


@pytest.mark.parametrize("count", [0, 1, 2])
def test_f1_to_f2_finished_report_with_measured_pairs(tmp_path, frozen, count):
    case = ReportSearch(tmp_path, frozen, count)
    outputs = case.render()
    assert len(case.verification.front) == count
    report = outputs.report.read_text(encoding="utf-8")
    sheet = outputs.basis_sheet.read_text(encoding="utf-8")
    chart = outputs.plot.read_text(encoding="utf-8")
    assert report.splitlines()[2] == "## Basis and limitations"
    assert sheet.splitlines()[2] == "## Basis and limitations"
    assert "Reference comparisons" in sheet and "not yet verified" in sheet
    assert "User acceptances" in report and "unexplained" in report
    assert "estimate class and its accuracy band have not been established" in report
    assert "adjusted tray location" in report and "feed answer never used" in report
    count_design = sum(
        row["origin"] in ("screening", "init") for row in case.verification.rows
    )
    assert f"of {count_design} current-base" in report and count_design >= 19
    assert "five-metric diagnostic" in report and "Plausibility checks" in report
    assert "3% social rate" in report
    if count:
        assert "USD/t CO₂e avoided" in report
    hv = list(csv.DictReader(outputs.hv_history.read_text().splitlines()))
    paid = [r for r in case.verification.rows if r["origin"] in f2.SEARCH_ORIGINS]
    assert len(hv) == len(paid)
    assert [int(r["paid_search_rows"]) for r in hv] == list(range(1, len(paid) + 1))
    assert all(row["origin"] not in ("verify", "eps_pair") for row in hv)
    if count:
        assert "verified designs" in chart.lower()
        screening = json.loads(
            (case.folder / "screening.json").read_text(encoding="utf-8")
        )
        if any(
            item.get("one_signed") for item in screening.get("variables", {}).values()
        ):
            assert "no modelled penalty opposes it" in report
        assert "at_limit".replace("_", "\\_") in report or "At limit" in report
        assert "Weight" in report or "weights" in report
        assert "unassessed" in report
    else:
        assert "no verified feasible design" in chart
        assert report.index("Constraint diagnostics") < report.index(
            "## Verified designs"
        )
        assert all(float(r["hypervolume"]) == 0 for r in hv)


def test_pre_phase_one_no_reference(tmp_path, frozen):
    case = ReportSearch(tmp_path, frozen, 0, pre_phase=True)
    out = case.render()
    assert "diagnostic\\_before\\_phase1" in out.report.read_text(encoding="utf-8")
    assert (
        list(csv.DictReader(out.hv_history.read_text().splitlines()))[0]["hypervolume"]
        == ""
    )
    assert "No scenario assessment" in out.report.read_text(encoding="utf-8")


def _observation(i, metrics, origin="init", base=BASE, status="ok"):
    return {
        "eval_id": i,
        "origin": origin,
        "base_case_id": base,
        "metrics": dict(zip(f2.METRICS, metrics, strict=True)) if metrics else {},
        "gate": {
            "status": status,
            "slacks": {"constraint": -4},
            "scaled_slacks": {"constraint": -1.0},
        },
    }


def test_diagnostics_count_physically_invalid_missing_failed_and_outside_cohort():
    rows = [
        _observation(1, (1, 2, 3, 7, 0)),
        _observation(2, (1, 2, 3, 7, 1), "screening"),
        _observation(3, (1, 2, 3, 7, -0.01)),
        _observation(4, (1, 2, 3, 7, 1.2)),
        _observation(5, (0, 6, None, 7, 0.2)),
        _observation(6, None, status="failed"),
        _observation(7, (1, 0, 3, 7, 0.8), "base"),
        _observation(8, (1, 0, 3, 7, 0.8), "verify"),
        _observation(9, (1, 0, 3, 7, 0.8), base="another"),
        _observation(10, (1, 0, 3, 7, 0.8), "densify"),
    ]
    d = f2.design_diagnostics(rows, BASE)
    assert d["ids"] == [1, 2]
    assert d["counts"] == dict(
        eligible_origins=6, stage1_failed=1, missing_metric=1, invalid_purity=2
    )
    assert d["relations"] == {("right", "equal"): 1}
    assert all(x is None for x in d["spearman"].values())


def test_diagnostics_tied_ranks_and_hidden_cost_energy_tradeoff():
    rows = [
        _observation(1, (1, 4, 1, 9, 0.7)),
        _observation(2, (2, 4, 2, 4, 0.7)),
        _observation(3, (3, 1, 5, 3, 0.5)),
    ]
    d = f2.design_diagnostics(rows, BASE)
    assert d["spearman"][f2.METRICS[0], f2.METRICS[1]] == pytest.approx(-0.8660254)
    assert d["relations"]["incomparable", "left"] == 1
    assert sum(d["relations"].values()) == 3


def test_hv_origin_population_and_measured_slacks():
    rows = [
        _observation(1, (1, 3, 2, 3, 0.9), "base"),
        _observation(2, (2, 1, 1, 3, 0.9), "screening"),
        _observation(3, (-100, -100, -100, 3, 0.9), "eps_pair"),
        _observation(4, (0, 0, 0, 3, 0.9), "densify"),
        _observation(5, (1, 3, 2, 3, 0.9), "backbone"),
    ]
    for r in rows[:3] + rows[4:]:
        r["gate"].update(slacks={"constraint": 0}, scaled_slacks={"constraint": 0})
    hx = list(
        csv.DictReader(
            io.StringIO(
                f2._hv_history(
                    rows,
                    BASE,
                    {"values": dict.fromkeys(f2.OBJECTIVES, 4)},
                    ["constraint"],
                )
            )
        )
    )
    assert [float(r["hypervolume"]) for r in hx] == [6, 20, 20, 20]
    assert [r["eval_id"] for r in hx] == ["1", "2", "4", "5"]


def test_safe_script_encoding_and_missing_series():
    assert "</script>" not in f2._safe_script_data(
        {"x": "</script><script>alert('bad')</script>"}
    )
    p = {
        "eval_id": 8,
        "metrics_verified": dict(zip(f2.METRICS, (1, -6, 4, None, 0.997), strict=True)),
    }
    content, name = f2._plots([p])
    assert "0 of 1" in content
    assert name.startswith(("self-contained", "Plotly"))
    assert (
        "https://cdn.plot.ly" not in content
        if name.startswith("self-contained")
        else "embedded" in name
    )


def test_stale_f1_delivery_or_changed_ledger_cannot_replace_report(tmp_path, frozen):
    case = ReportSearch(tmp_path, frozen, 1)
    out = case.render()
    original = out.report.read_bytes()
    case.delivery = replace(
        case.delivery, selection={**case.delivery.selection, "recommended_ids": []}
    )
    with pytest.raises(f1_delivery.DeliveryError):
        case.render()
    assert out.report.read_bytes() == original
    case.delivery = f1_delivery.write_front(
        case.folder, case.verification, case.settings
    )
    row = copy.deepcopy(case.ledger.rows[-1])
    row["eval_id"] += 1
    case.ledger.append(row)
    with pytest.raises(f1_delivery.DeliveryError, match="generation"):
        case.render()
    assert out.report.read_bytes() == original


def test_replacement_rolls_back_on_busy_second_file(tmp_path, monkeypatch):
    for name in ["basis_sheet.md", "report.md"]:
        (tmp_path / name).write_text("previous " + name)
    original = os.replace

    def refuse(src, dst):
        if Path(dst).name == "report.md":
            raise PermissionError("busy")
        return original(src, dst)

    monkeypatch.setattr(f2.os, "replace", refuse)
    with pytest.raises(PermissionError):
        f2._publish(tmp_path, {"basis_sheet.md": "next", "report.md": "next report"})
    assert (tmp_path / "basis_sheet.md").read_text() == "previous basis_sheet.md"
    assert (tmp_path / "report.md").read_text() == "previous report.md"


def test_foreign_plot_directory_is_refused(tmp_path):
    dest = tmp_path / "owned"
    dest.mkdir()
    (dest / "plots").write_text("unrelated")
    with pytest.raises(f2.ReportError, match="ordinary"):
        f2._publish(dest, {"plots/fronts.html": "x"})
    assert (dest / "plots").read_text() == "unrelated"


def test_local_renderer_brushes_linked_subjects_and_resets():
    """Execute the shipped client against a tiny DOM without opening a browser."""
    import builtins
    import re
    import shutil
    import subprocess
    from unittest.mock import patch

    node = shutil.which("node")
    if node is None:
        pytest.skip(
            "the optional Node CLI is needed to exercise the client-side brushes"
        )
    points = [
        {
            "eval_id": 11,
            "metrics_verified": dict(zip(f2.METRICS, (1, -2, 4, 5, 1.0), strict=True)),
        },
        {
            "eval_id": 17,
            "metrics_verified": dict(zip(f2.METRICS, (3, -3, 4, 8, 0.9), strict=True)),
        },
        {
            "eval_id": 24,
            "metrics_verified": dict(
                zip(f2.METRICS, (6, -4, 4, None, 0.5), strict=True)
            ),
        },
    ]
    original_import = builtins.__import__

    def without_plotly(name, *args, **kwargs):
        if name == "plotly" or name.startswith("plotly."):
            raise ModuleNotFoundError("No module named 'plotly'", name="plotly")
        return original_import(name, *args, **kwargs)

    with patch("builtins.__import__", without_plotly):
        page, name = f2._plots(points)
    assert name == "self-contained local renderer"
    assert "2 of 3" in page
    assert not re.search(r"<(?:script|link)\b[^>]*(?:src|href)=", page, flags=re.I)
    data = re.search(r'id="chart-data">([^<]+)</script>', page).group(1)
    script = re.findall(r"<script>(.*?)</script>", page, flags=re.S)[-1]
    environment = """
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const {data,script}=JSON.parse(fs.readFileSync(0,'utf8'));
class Elem {
 constructor(tag){this.tag=tag;this.children=[];this.attrs={};this.events={};this.textContent='';}
 append(...xs){this.children.push(...xs);}
 appendChild(x){this.children.push(x);}
 replaceChildren(){this.children=[];}
 setAttribute(k,v){this.attrs[k]=String(v);}
 addEventListener(k,fn){this.events[k]=fn;}
}
const els=Object.fromEntries(['chart-data','count','ids','pairs','parallel','filters','reset'].map(k=>[k,new Elem(k)]));
els['chart-data'].textContent=data;
const document={getElementById:k=>els[k],createElement:t=>new Elem(t),createElementNS:(_,t)=>new Elem(t)};
vm.runInNewContext(script,{document});
const walk=(el,tag)=>el instanceof Elem?[...(el.tag===tag?[el]:[]),...el.children.flatMap(c=>walk(c,tag))]:[];
assert.equal(els.pairs.children.length,3);
assert.equal(walk(els.pairs,'circle').length,9);
assert.equal(walk(els.parallel,'polyline').length,2);
assert.equal(els.filters.children.length,5);
const sliders=walk(els.filters,'input');
assert.equal(sliders.length,10);
assert.equal(sliders[4].disabled,true);assert.equal(sliders[5].disabled,true);
sliders[0].value=1000;sliders[0].events.input();
assert.equal(els.ids.textContent,'Selected subjects: 24');
assert.equal(walk(els.pairs,'circle').filter(d=>d.attrs.opacity==='1').length,3);
assert.equal(walk(els.parallel,'polyline').filter(d=>+d.attrs.opacity>.5).length,0);
els.reset.events.click();assert.equal(els.ids.textContent,'Selected subjects: 11, 17, 24');
assert(!/NaN|Infinity/.test(JSON.stringify(els.parallel.children)));
"""
    proc = subprocess.run(
        [node, "-e", environment],
        input=json.dumps({"data": data, "script": script}),
        capture_output=True,
        text=True,
        check=False,
        timeout=20,
    )
    assert proc.returncode == 0, proc.stderr


def test_report_only_finance_rerender_costs_no_solve_or_change_to_f1(
    tmp_path, frozen, monkeypatch
):
    from sketch2sim.optim import scenario_evidence

    def unexpected(*args, **kwargs):
        raise AssertionError("a presentation-only rerun called an assessor")

    monkeypatch.setattr(scenario_evidence, "assess_tray_efficiency", unexpected)
    case = ReportSearch(tmp_path, frozen, 2)
    first = case.render()
    old = first.report.read_text(encoding="utf-8")
    fixed_files = [
        case.folder / "evaluations.jsonl",
        case.folder / "search.json",
        case.folder / "pareto_front.json",
        *(case.folder / "verified").iterdir(),
        *(case.folder / "pareto").iterdir(),
    ]
    stable = {p: p.read_bytes() for p in fixed_files}
    inputs = copy.deepcopy(case.settings)
    inputs["economics"]["sensitivity"][0]["label"] = (
        "Independent presentation sensitivity"
    )
    inputs["sha256"] = settings_sha256(inputs)
    case.settings = inputs
    fresh = case.render()
    assert "Independent presentation sensitivity" not in old
    assert "Independent presentation sensitivity" in fresh.report.read_text(
        encoding="utf-8"
    )
    assert stable == {p: p.read_bytes() for p in fixed_files}
    inputs["run"]["weights"][f2.OBJECTIVES[0]]["value"] = 7
    inputs["sha256"] = settings_sha256(inputs)
    with pytest.raises(f2.ReportError, match="weights"):
        case.render()
    case.delivery = f1_delivery.write_front(case.folder, case.verification, inputs)
    case.render()
    assert stable[fixed_files[0]] == fixed_files[0].read_bytes()


def test_report_recovers_interrupted_bundle_without_replacing_foreign_bytes(tmp_path):
    import hashlib

    previous = b"# Previous report\n"
    interim = b"# Unfinished report\n"
    pending = tmp_path / ".nominal-report-pending"
    pending.mkdir()
    (pending / "report.md.old").write_bytes(previous)
    (tmp_path / "report.md").write_bytes(b"other owner data")
    changes = {
        "report.md": [
            hashlib.sha256(previous).hexdigest(),
            hashlib.sha256(interim).hexdigest(),
        ]
    }
    (pending / "bundle.json").write_text(json.dumps(changes))
    with pytest.raises(f2.ReportError, match="changed externally"):
        f2._publish(tmp_path, {"report.md": "# New"})
    assert (tmp_path / "report.md").read_bytes() == b"other owner data"
    (tmp_path / "report.md").write_bytes(interim)
    f2._rollback(tmp_path)
    assert (tmp_path / "report.md").read_bytes() == previous
    assert not pending.exists()
    f2._publish(tmp_path, {"report.md": "# New"})
    assert (tmp_path / "report.md").read_bytes() == b"# New\n"


def test_foreign_cold_metrics_cannot_be_rendered_with_true_index(tmp_path, frozen):
    case = ReportSearch(tmp_path, frozen, 1)
    original = case.render().report.read_bytes()
    point = case.verification.front[0]
    wrong = copy.deepcopy(point.verify)
    wrong["metrics"]["opex_MUSD_y"] = 1000000000
    case.verification = replace(
        case.verification, front=(replace(point, verify=wrong),)
    )
    with pytest.raises(f1_delivery.DeliveryError, match="generation"):
        case.render()
    assert (case.folder / "report.md").read_bytes() == original


def test_stored_basis_and_screening_cannot_silently_change(tmp_path, frozen):
    case = ReportSearch(tmp_path, frozen, 0)
    with pytest.raises(f2.ReportError, match="phase-0"):
        case.render(screening={"variables": {}})
    (case.folder.parent.parent / "design_basis.json").write_text(
        json.dumps({"different": True})
    )
    with pytest.raises(f2.ReportError, match="design_basis"):
        case.render()
    assert not (case.folder / "report.md").exists()


def test_unavailable_metric_and_invalid_purity_are_both_identified():
    row = _observation(8, (1, None, 2, 5, -0.4))
    data = f2.design_diagnostics([row], BASE)
    assert data["ids"] == []
    assert data["counts"] == {
        "eligible_origins": 1,
        "overlap": 1,
        "invalid_purity": 1,
        "missing_metric": 1,
    }


def test_w9_matrix_is_content_addressed_and_weight_rerender_preserves_it(
    tmp_path, frozen
):
    import hashlib

    case = ReportSearch(tmp_path, frozen, 2)
    report = case.render()
    receipts = case.folder / "report_evidence" / "w9" / "reports"
    (receipt,) = tuple(receipts.iterdir())
    body = receipt.read_bytes()
    matrix = json.loads(body)
    assert hashlib.sha256(body).hexdigest() == receipt.stem
    assert receipt.relative_to(case.folder).as_posix() in report.report.read_text(
        encoding="utf-8"
    )
    assert matrix["search_id"] == case.identity.search_id
    assert all(
        v["coverage"]["selected"] == len(matrix["cohort"]) for v in matrix["variants"]
    )
    assert any(
        c["outcome"] == "unassessed" for v in matrix["variants"] for c in v["cells"]
    )
    case.render()
    assert list(receipts.iterdir()) == [receipt]
    case.settings = copy.deepcopy(case.settings)
    case.settings["run"]["weights"][f2.OBJECTIVES[0]]["value"] = 7
    case.settings["sha256"] = settings_sha256(case.settings)
    case.delivery = f1_delivery.write_front(
        case.folder, case.verification, case.settings
    )
    case.render()
    assert receipt.read_bytes() == body
    assert len(list(receipts.iterdir())) == 2


def test_tampered_frozen_tolerance_prevents_report(tmp_path, frozen):
    case = ReportSearch(tmp_path, frozen, 1)
    case.verification = replace(case.verification, epsilon={})
    with pytest.raises(f1_delivery.DeliveryError, match="generation"):
        case.render()
    assert not (case.folder / "report.md").exists()


def test_c0_estimate_context_keeps_unsupported_percentage_unestablished():
    basic = f2._estimate_section(
        {"method": "Study equipment estimate", "accuracy_band": "±77% unverified"}
    )
    for field in (
        "Cost-estimation method",
        "Estimate class",
        "Lower accuracy bound",
        "Upper accuracy bound",
        "Applicable cost and design scope",
        "Evidence",
        "Recorded status",
    ):
        assert field in basic
    assert "±77% unverified" in basic and "have not been established" in basic
    cited_record = {
        "method": "Example procedure",
        "estimate_class": "fixture estimate class",
        "accuracy_bounds": {"lower_pct": -12, "upper_pct": 23},
        "scope": "fictional equipment only",
        "source": "synthetic study",
        "evidence": "test calculation",
        "status": "not yet verified",
    }
    cited = f2._estimate_section(cited_record)
    assert "| Lower accuracy bound (%) | -12 |" in cited
    assert "| Upper accuracy bound (%) | 23 |" in cited
    assert "study" in cited and "not yet verified" in cited
    assert "have not been established" in cited
    qualified = f2._estimate_section({**cited_record, "status": "verified"})
    assert "record marks this estimate class and interval verified" in qualified
    assert "Economic materiality remains unresolved" in cited
    assert "joint evidence" in qualified


def test_emissions_and_costs_from_verified_e2_ledger():
    from types import SimpleNamespace

    from sketch2sim.optim.metrics_engine import FLAG_PROCESS_CO2, FLAG_PURGE_CO2

    ledger = {
        "metrics": {"co2e_kg_t": 18.2, "co2e_annual_t_y": 4.8, "opex_MUSD_y": -5},
        "e2_breakdown": {
            "co2e_kg_h": {
                "scope1_fired": 10.3,
                "scope1_steam": 20.4,
                "scope2": 30.5,
                "process": 0.0,
                "purge_combustion": 90.8,
            },
            "utility_cost_by_unit_MUSD_y": {"T-101": 2.0},
            "raw_material_cost_MUSD_y": {"feed stream": 3},
            "credit_MUSD_y": {"purge by-product": 10},
            "prices_used": ["prices.feed", "prices.fuel"],
        },
        "e2_flags": {
            "co2e_kg_t": [FLAG_PROCESS_CO2],
            "purge_combustion": [FLAG_PURGE_CO2],
            "opex_MUSD_y": ["fuel-source test qualification"],
        },
    }
    item = SimpleNamespace(subject={"eval_id": 7}, verify=ledger)
    result = f2._engineering_section(SimpleNamespace(front=[item]))
    assert "| 7 | 10.3 | 20.4 | 30.5 | 0 | 90.8 | 18.2 | 4.8 |" in result
    assert "Scope 1 steam" in result and "Scope 2 electricity" in result
    assert "Conditional purge-combustion potential" in result
    assert (
        "no CO2 among the components" in result
        and "Scope 1+2 excludes this potential" in result
    )
    assert "| 7 | Fuel or by-product credit | purge by-product | 10 |" in result
    assert "| 7 | 2 | 3 | 10 | -5 | -5 |" in result
    assert (
        "fuel-source test qualification" in result
        and "OpEx can therefore be negative" in result
    )
    item.verify = {"metrics": ledger["metrics"], "e2_breakdown": {"prices_used": []}}
    absent = f2._engineering_section(SimpleNamespace(front=[item]))
    assert (
        "| 7 | unavailable | unavailable | unavailable | unavailable | unavailable | 18.2 | 4.8 |"
        in absent
    )
    assert "no CO2 among the components" not in absent


def test_calibration_provenance_excluded_read_reasons_and_estimator_disagreement():
    from types import SimpleNamespace

    rows = [
        {"eval_id": 1, "metrics": {"purity": 0.98}},
        {"eval_id": 22, "metrics": {"purity": 1.03}},
        {"eval_id": 27, "gate": {"status": "failed", "failure_label": "balance"}},
    ]
    links = [
        {"subject": 1, "check": 22, "status": "observed"},
        {"subject": 4, "status": "missing_receipt"},
        {"subject": 7, "check": 27, "status": "failed_receipt"},
    ]
    evidence = {
        "estimator": "nearest_rank",
        "percentile": 95,
        "minimum_usable": 20,
        "slack_difference": "absolute_scaled",
        "links": links,
        "metrics": {
            "purity": {"n": 0, "usable_subjects": [], "missing_read_subjects": [1]}
        },
        "constraints": {},
    }
    comparison = {
        "nearest_rank": {
            "initial_candidates": [1],
            "candidates": [1],
            "membership_changed": [],
            "at_limit": {1: []},
            "pending": [],
        },
        "linear": {
            "initial_candidates": [1],
            "candidates": [1, 9],
            "membership_changed": [9],
            "at_limit": {9: ["bed"]},
            "pending": [],
        },
    }
    v = SimpleNamespace(
        rows=rows, pair_evidence=evidence, estimator_comparison=comparison
    )
    pending = f2._calibration_section(v, {})
    assert "has not been published to search.json" in pending
    assert (
        "| Metric | Product purity (mole fraction) | 0 | 3 | none | 1 | 7 | 4 |"
        in pending
    )
    assert "| metrics | purity | 1 | measured | purity outside" in pending
    assert "1.03" in pending and "balance" in pending
    assert "| linear | 1 | 1, 9 | 9 | 9 = bed |" in pending
    stored = f2._calibration_section(v, {"epsilon_pairs": copy.deepcopy(evidence)})
    assert "complete pair evidence is stored" in stored
    assert "phase 1" in f2._front_state("diagnostic_before_phase1")
    assert "has incomplete measured evidence" in f2._front_state("incomplete_evidence")
    assert "approved nominal estimator is nearest rank" in f2._front_state(
        "estimator_sensitive"
    )
    assert "calibration" in f2._front_state("insufficient_calibration")


def test_source_change_after_first_replacement_rolls_back_entire_report(tmp_path):
    for name in ("basis_sheet.md", "report.md"):
        (tmp_path / name).write_text("old state", encoding="utf-8")
    checks = []

    def validate():
        checks.append(True)
        if len(checks) == 2:
            raise f2.ReportError("source was reopened")

    with pytest.raises(f2.ReportError, match="reopened"):
        f2._publish(
            tmp_path,
            {"basis_sheet.md": "new basis", "report.md": "stale completion"},
            validate=validate,
        )
    assert len(checks) == 2
    assert all(
        (tmp_path / name).read_text(encoding="utf-8") == "old state"
        for name in ("basis_sheet.md", "report.md")
    )
    assert not (tmp_path / ".nominal-report-pending").exists()


def test_aggregate_only_historical_report_uses_f1_producing_identity(tmp_path, frozen):
    case = ReportSearch(tmp_path, frozen, 1, legacy=True)
    stored = SearchRecord(case.folder).data
    assert stored["search_id"] == case.identity.search_id
    assert not set(case.identity.as_dict()).intersection(stored)
    files = case.render()
    text = files.report.read_text(encoding="utf-8")
    assert case.identity.search_id in text
    assert "complete pair evidence is stored in search.json" in text
    assert "Scope 1 fired" in text and "Purge fuel" in text
    assert "process CO2" in text


def test_reopened_terminal_with_no_new_rows_cannot_publish_a_finished_report(
    tmp_path, frozen
):
    case = ReportSearch(tmp_path, frozen, 1)
    out = case.render()
    previous = {
        p: p.read_bytes()
        for p in (
            out.report,
            out.plot,
            out.basis_sheet,
            out.hv_history,
            case.folder / "evaluations.jsonl",
        )
    }
    record = SearchRecord(case.folder)
    record.update({"stop_rule": None})
    status = f2.report_status(case.folder)
    assert status.status == "stale" and "search.json" in status.detail
    with pytest.raises(f1_delivery.DeliveryError, match="generation"):
        case.render()
    assert all(p.read_bytes() == body for p, body in previous.items())


def test_external_candidate_attempt_and_selection_retrievable_from_published_receipt(
    tmp_path, frozen, monkeypatch
):
    import hashlib
    import re

    from sketch2sim.optim import scenario_evidence as w9

    from . import test_scenario_evidence as external

    case = ReportSearch(tmp_path, frozen, 2, manifest=external.nominal_manifest())
    monkeypatch.setattr(external, "nominal_search_id", lambda: case.identity.search_id)
    outside = tmp_path / "separate-generated-w9-evidence"
    p = case.delivery.points[0]
    idx = p["eval_id"]
    v = next(x.verify for x in case.verification.front if x.subject["eval_id"] == idx)
    variant = next(x for x in w9.scenario_variants(case.register) if x["route"] == "E2")
    case_pin = case.delivery.files_sha256[f"pareto/point_{idx}.hsc"]
    handoff = external.stage_bundle(tmp_path, case.register, v, case_pin)
    source_bytes = {
        key: (handoff["root"] / f"w9_{key}.json").read_bytes()
        for key in ("controls", "observation")
    }
    attempted = w9.record_assessment(
        evidence_dir=outside,
        register=case.register,
        variant_key=variant["key"],
        point=p,
        verify_row=v,
        case_sha256=case_pin,
        point_file_sha256=case.delivery.files_sha256[f"pareto/point_{idx}.json"],
        search_id=case.identity.search_id,
        attempt=1,
        outcome="failed",
        values={},
        reason="intentionally unverified fixture attempt",
        at_limit=(),
        source={"route": "E2", "scope": "stand-in only, no native or E2 dispatch"},
        trusted_sources=handoff,
    )
    original = attempted.read_bytes()
    first = case.render(evidence_dir=outside)
    link = re.search(
        r"\[Full scenario matrix and evidence hashes\]\(([^)]+)\)",
        first.report.read_text(encoding="utf-8"),
    )
    assert link is not None
    receipt = first.report.parent / link.group(1)
    root = receipt.parents[2]
    # The original attempt is no longer available at the input path.
    attempted.write_bytes(b"replacement generated test artifact")
    for key in source_bytes:
        (handoff["root"] / f"w9_{key}.json").write_bytes(
            b"replacement generated sidecar"
        )
    case.settings = copy.deepcopy(case.settings)
    case.settings["run"]["weights"][f2.OBJECTIVES[0]]["value"] = 7
    case.settings["sha256"] = settings_sha256(case.settings)
    case.delivery = f1_delivery.write_front(
        case.folder, case.verification, case.settings
    )
    case.render()  # new selection with no source evidence
    snapshot = json.loads(receipt.read_bytes())
    assert hashlib.sha256(receipt.read_bytes()).hexdigest() == receipt.stem
    assert snapshot["custody"]["register"] == case.register
    assert (
        len(snapshot["custody"]["verified_population"])
        == len(snapshot["custody"]["verify_rows"])
        == 2
    )
    saved = next(
        x
        for variant in snapshot["variants"]
        for cell in variant["cells"]
        for x in cell["attempts"]
    )
    stored = (root / saved["file"]).read_bytes()
    assert stored == original
    assert hashlib.sha256(stored).hexdigest() == saved["sha256"]
    attempt = json.loads(stored)["assessment"]
    assert attempt["point"]["eval_id"] == idx
    assert attempt["outcome"] == "unassessed"
    proof = attempt["source"]["provided_artifacts"]
    assert proof is not None, attempt["reason"]
    for key, body in source_bytes.items():
        assert proof[f"{key}_json"].encode("utf-8") == body
        assert hashlib.sha256(body).hexdigest() == proof[f"{key}_sha256"]
    assert snapshot["custody"]["attempt_files"][saved["sha256"]] == saved["file"]


def test_unknown_verified_emission_breakdown_remains_unknown_in_published_report(
    tmp_path, frozen
):
    case = ReportSearch(tmp_path, frozen, 1, economics=False)
    output = case.render(estimate={"method": "study estimate"})
    report = output.report.read_text(encoding="utf-8")
    section = report.split("## Verified carbon and operating-cost breakdowns", 1)[
        1
    ].split("\n## ", 1)[0]
    idx = case.delivery.points[0]["eval_id"]
    assert (
        f"| {idx} | unavailable | unavailable | unavailable | unavailable | unavailable |"
        in section
    )
    assert "no CO2 among the components" not in section
    assert "| Cost-estimation method | study estimate |" in report
    assert "| Lower accuracy bound (%) | unavailable |" in report
    assert "have not been established" in report


@pytest.mark.parametrize(
    "status",
    ["insufficient_calibration", "estimator_sensitive", "incomplete_evidence"],
)
def test_unresolved_fronts_retain_the_actual_e3_pair_evidence(tmp_path, frozen, status):
    def measured_variant(row):
        if row["origin"] == "eps_pair" and row["verifies"] == 1:
            if status == "insufficient_calibration":
                row["metrics"]["capex_MUSD"] = None
            elif status == "estimator_sensitive":
                gate = row["gate"]
                key = next(iter(gate["slacks"]))
                gate["slacks"][key] += 1000
                gate["scaled_slacks"][key] += 100
        if row["origin"] == "verify" and status == "incomplete_evidence":
            row["metrics"]["capex_MUSD"] = None

    case = ReportSearch(tmp_path, frozen, 1, transform=measured_variant)
    expected = "verified_front" if status == "estimator_sensitive" else status
    assert case.verification.status == expected
    assert bool(case.delivery.points) == (expected == "verified_front")
    output = case.render()
    report = output.report.read_text(encoding="utf-8")
    chart = output.plot.read_text(encoding="utf-8")
    if expected != "verified_front":
        assert f2._front_state(status) in report and f2._front_state(status) in chart
        assert "classification comparison is unavailable" in report
    assert "The assessed search has no verified feasible design." not in report
    evidence = case.verification.pair_evidence
    if status == "insufficient_calibration":
        metrics = evidence["metrics"]["capex_MUSD"]
        assert metrics["n"] == 19 and metrics["missing_read_subjects"] == [1]
        assert "has not been published to search.json" in report
        assert "missing or non-finite metric" in report
    else:
        assert "complete pair evidence is stored in search.json" in report
        assert evidence["metrics"]["capex_MUSD"]["n"] == 20
    if status == "estimator_sensitive":
        comparison = case.verification.estimator_comparison
        assert (
            comparison["nearest_rank"]["at_limit"] != comparison["linear"]["at_limit"]
        )
        assert "Near-limit outcomes by subject" in report
        assert "Nearest-rank 95th percentile and linear interpolation" in report
        for difference in case.verification.estimator_disclosure["differences"]:
            official, alt = difference["nearest_rank"], difference["linear"]
            assert any(
                line.startswith(f"| {difference['eval_id']} | ")
                and f"| {f2._cell(official['at_limit'])} | {f2._cell(alt['on_front'])} | {f2._cell(alt['disposition'])} | {f2._cell(alt['at_limit'])} |"
                in line
                for line in report.splitlines()
            )
        assert case.verification.estimator_disclosure["differences"]
    if status == "incomplete_evidence":
        assert "verified\\_missing\\_objective" in report


def _change_presentation(case):
    case.settings = copy.deepcopy(case.settings)
    case.settings["run"]["weights"][f2.OBJECTIVES[0]]["value"] = 7
    case.settings["sha256"] = settings_sha256(case.settings)
    case.delivery = f1_delivery.write_front(
        case.folder, case.verification, case.settings
    )


def test_report_status_distinguishes_an_old_intact_bundle_from_new_front_and_retry(
    tmp_path, frozen, monkeypatch
):
    case = ReportSearch(tmp_path, frozen, 2)
    first = case.render(presentation_run_id="r-test")
    status = f2.report_status(case.folder)
    assert (
        status.status == "current" and status.front_sha256 == status.report_front_sha256
    )
    original = first.report.read_bytes()
    for old in (first.report, first.basis_sheet, first.plot):
        assert status.front_sha256 in old.read_text(encoding="utf-8")
    _change_presentation(case)
    changed = f2.report_status(case.folder)
    assert (
        changed.status == "stale" and changed.report_front_sha256 == status.front_sha256
    )
    assert changed.front_sha256 != status.front_sha256
    assert first.report.read_bytes() == original
    before = (case.folder / "evaluations.jsonl").read_bytes()
    original_replace = os.replace

    def interrupted(src, dest):
        if Path(dest) == case.folder / f2._GENERATION and str(src).endswith(".new"):
            raise PermissionError("interrupted report generation receipt")
        return original_replace(src, dest)

    with monkeypatch.context() as patch:
        patch.setattr(os, "replace", interrupted)
        with pytest.raises(PermissionError, match="interrupted"):
            case.render()
    assert (
        f2.report_status(case.folder).status == "stale"
        and first.report.read_bytes() == original
    )
    second = case.render()
    assert f2.report_status(case.folder).status == "current"
    assert (case.folder / "evaluations.jsonl").read_bytes() == before
    second.report.write_bytes(original)
    assert f2.report_status(case.folder).status == "unverified"
    # Changing an output digest in a re-sealed index cannot relabel the authentic A report.
    index_path = case.folder / f2._GENERATION
    envelope = json.loads(index_path.read_bytes())
    envelope["generation"]["outputs_sha256"]["report.md"] = f2._sha(original)
    envelope["sha256"] = f2._sha(f2._json_content(envelope["generation"]))
    index_path.write_bytes(f2._json_content(envelope))
    check = f2.report_status(case.folder)
    assert check.status == "unverified" and "identifies a different" in check.detail


def test_bound_prior_sources_survive_a_later_base_and_reject_unrelated_current_inputs(
    tmp_path, frozen
):
    case = ReportSearch(tmp_path, frozen, 1, legacy=True)
    first = case.render()
    original_report = first.report.read_bytes()
    root = case.folder.parent.parent
    saved = json.loads((case.folder / f2._GENERATION).read_bytes())["generation"]
    source_file = f2._source_file(case.folder, saved["source_sha256"])
    source = json.loads(source_file.read_bytes())
    assert source["binding"]["producer_run_id"] == "r-test"
    for name in ("design_basis.json", "modelling_register.json"):
        assert source["documents"][name]["text"].encode() == (root / name).read_bytes()
    run = f2.RunFolder(root.parent, root.name)
    data = run.read_manifest()
    data["invocations"].append(
        {"run_id": "later-base", "m2": {"base_case_id": "foreign-base"}}
    )
    run.manifest_path.write_text(json.dumps(data), encoding="utf-8")
    (root / "design_basis.json").write_text('{"foreign":"basis"}', encoding="utf-8")
    (root / "modelling_register.json").write_text(
        '{"foreign":"register"}', encoding="utf-8"
    )
    assert (
        case.render(design_basis=None, register=None).report.read_bytes()
        == original_report
    )
    with pytest.raises(f2.ReportError, match="bound design_basis"):
        case.render(design_basis={"foreign": "basis"})
    with pytest.raises(f2.ReportError, match="bound modelling_register"):
        case.render(register={"foreign": "register"})


def test_direct_historical_source_bytes_require_independent_producing_pins(
    tmp_path, frozen
):
    import hashlib

    case = ReportSearch(tmp_path, frozen, 1)
    root = case.folder.parent.parent
    run = f2.RunFolder(root.parent, root.name)
    manifest = run.read_manifest()
    entry = next(r for r in manifest["invocations"] if r["run_id"] == "r-test")
    historical_base = root / "base" / "original" / "base.hsc"
    historical_base.parent.mkdir(parents=True)
    historical_base.write_bytes(b"inert measured base for the producing input receipt")
    paid = sum(r["origin"] in f2.SEARCH_ORIGINS for r in case.verification.rows)
    entry.setdefault("m2", {}).update(
        purpose="search",
        disposition="complete",
        stop_rule=case.rec.get("stop_rule"),
        paid_before=0,
        paid_after=paid,
        paid_this_invocation=paid,
        d1_run_id="checked-inert-d1",
        base_sha256=hashlib.sha256(historical_base.read_bytes()).hexdigest(),
        settings_sha256=case.settings["sha256"],
        search_id=case.identity.search_id,
        base_case_id=case.verification.base_case_id,
        manifest_sha256=case.identity.manifest_sha256,
    )
    original = root / "earlier-checked-inputs"
    original.mkdir()
    paths = {}
    for name, key in (
        ("design_basis.json", "design_basis"),
        ("modelling_register.json", "modelling_register"),
    ):
        body = (root / name).read_bytes()
        path = original / name
        path.write_bytes(body)
        entry["m2"][key + "_sha256"] = hashlib.sha256(body).hexdigest()
        # No prior report and the optional original pathname is unavailable.
        entry["m2"][key + "_path"] = str(root / "absent" / name)
        (root / name).write_text('{"later":true}', encoding="utf-8")
        paths[key] = path
    manifest["invocations"].append(
        {"run_id": "later-base", "base_case_id": "another-base"}
    )
    run.manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(f2.ReportSourcesUnavailable) as failure:
        case.render(design_basis=None, register=None)
    assert len(failure.value.issues) == 2
    assert all("Original SHA256" in issue for issue in failure.value.issues)
    register_name = "modelling_register.json"
    required = (register_name,)
    pin = f2._sha(paths["modelling_register"].read_bytes())
    with pytest.raises(f2.ReportSourcesUnavailable) as missing_register:
        f2.bind_report_sources(
            case.folder, case.verification, required_documents=required
        )
    assert missing_register.value.producer_sha256 == {register_name: pin}
    assert (
        len(missing_register.value.issues) == 1
        and register_name in missing_register.value.issues[0]
    )
    scoped = f2.bind_report_sources(
        case.folder,
        case.verification,
        required_documents=required,
        source_paths={register_name: paths["modelling_register"]},
    )
    assert scoped.register == case.register and set(scoped.documents) == set(required)
    assert "design_basis_sha256" not in scoped.anchors["r-test"]
    with pytest.raises(
        f2.ReportError, match="historical modelling_register"
    ) as mismatch:
        f2.bind_report_sources(
            case.folder,
            case.verification,
            required_documents=required,
            source_paths={register_name: root / register_name},
        )
    assert not isinstance(mismatch.value, f2.ReportSourcesUnavailable)
    with pytest.raises(f2.ReportError, match="historical design_basis"):
        case.render(source_paths={**paths, "design_basis": root / "design_basis.json"})
    with pytest.raises(f2.ReportError, match="historical modelling_register"):
        case.render(
            source_paths={
                "design_basis": paths["design_basis"],
                "register": root / "modelling_register.json",
            }
        )
    sources = f2.bind_report_sources(case.folder, case.verification, source_paths=paths)
    result = case.render(report_sources=sources)
    assert result.report.exists() and f2.report_status(case.folder).status == "current"
    archived = f2.bind_report_sources(case.folder, case.verification)
    assert archived.documents == sources.documents
    assert (
        f2.bind_report_sources(
            case.folder, case.verification, required_documents=required
        ).documents
        == scoped.documents
    )
    old_pin = entry["m2"]["modelling_register_sha256"]
    entry["m2"]["modelling_register_sha256"] = "8" * 64
    run.manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(
        f2.ReportError, match="disagrees with its producing C0"
    ) as conflict:
        f2.bind_report_sources(
            case.folder, case.verification, required_documents=required
        )
    assert not isinstance(conflict.value, f2.ReportSourcesUnavailable)
    entry["m2"]["modelling_register_sha256"] = old_pin
    # Guessed source fields on an ordinary C0 entry cannot establish D1 input custody.
    entry["m2"].pop("d1_run_id")
    run.manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(f2.ReportSourcesUnavailable, match="lack their producing D1"):
        f2.bind_report_sources(case.folder, case.verification, source_paths=paths)


@pytest.mark.parametrize(
    ("scenario_slack", "conditional"), [(-2.5, True), (200.0, False)]
)
def test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts(
    tmp_path, frozen, monkeypatch, scenario_slack, conditional
):
    from sketch2sim.optim import scenario_evidence as w9

    from . import test_scenario_evidence as native

    # A screened two-design tradeoff gives a unique nominal economic and weighted choice.
    for name, weight in zip(f2.OBJECTIVES, (3, 2, 1), strict=True):
        frozen["run"]["weights"][name]["value"] = weight
    frozen["sha256"] = settings_sha256(frozen)

    def original_readings(row):
        if row.get("raw") == {}:
            del row["raw"]  # Let the producing stand-in take its physical reading.
        native.nominal_native_read(row)
        if row["origin"] in f2.SEARCH_ORIGINS and row["eval_id"] in (1, 2):
            idx = row["eval_id"]
            row["metrics"].update(capex_MUSD=idx, opex_MUSD_y=idx, co2e_kg_t=3 - idx)
        gate = row["gate"]
        key = native.TEMP
        raw = 200.0 if gate["slacks"][key] > 0 else -200.0
        if row["origin"] == "eps_pair" and row["verifies"] == 1:
            raw += 100.0
        gate["slacks"][key], gate["scaled_slacks"][key] = raw, raw / 10

    case = ReportSearch(
        tmp_path,
        frozen,
        2,
        manifest=native.nominal_manifest(),
        transform=original_readings,
    )
    assert len(case.verification.front) == 2
    assert case.delivery.recommended_ids == case.delivery.tac_minimal_ids == (1,)
    variant = native.native(case.register)
    ids = [p["eval_id"] for p in case.delivery.points]
    assert ids == [1, 2]
    rows = [p.verify for p in case.verification.front]
    pins = {i: case.delivery.files_sha256[f"pareto/point_{i}.hsc"] for i in ids}
    fixture = case.delivery.points, rows, pins
    # The isolated test reader uses the same frozen case, measured nominal pairs,
    # typed variables and genuine A11b identity that the main F1 consumed.
    monkeypatch.setattr(native, "nominal_search_id", lambda: case.identity.search_id)
    monkeypatch.setattr(native, "synthetic_variables", case.variables.as_json)

    def from_f1(original, record, *, delta):
        record.update(
            epsilon_g=case.verification.epsilon_g,
            epsilon_pairs=case.verification.pair_evidence,
        )
        subjects = {r["subject"] for r in case.verification.pair_evidence["links"]}
        return [
            r
            for r in case.verification.rows
            if r["eval_id"] in subjects
            or r["origin"] == "eps_pair"
            and r["verifies"] in subjects
        ]

    monkeypatch.setattr(native, "calibration_fixture", from_f1)
    source = tmp_path / "separate-scenarios"
    source.mkdir()
    for idx, slack, measurements in (
        (1, scenario_slack, (1, 1, 2, 1)),
        (2, 200.0, (2, 2, 2, 2)),
    ):
        packet = native.native_bundle(
            source,
            fixture,
            variant,
            idx,
            measurements,
            "feasible",
            settings=case.settings,
            measured_slack=slack,
        )
        attempt = w9.record_assessment(
            evidence_dir=source,
            register=case.register,
            variant_key=variant["key"],
            point=case.delivery.points[idx - 1],
            verify_row=rows[idx - 1],
            case_sha256=pins[idx],
            point_file_sha256=case.delivery.files_sha256[f"pareto/point_{idx}.json"],
            attempt=1,
            outcome="feasible",
            values=dict(zip(w9.UNITS, measurements)),
            source={"route": "HYSYS", "scope": "inert independent fixture"},
            trusted_sources=packet,
            search_id=case.identity.search_id,
        )
        resolved = json.loads(attempt.read_bytes())["assessment"]
        assert "estimator_comparison" in resolved["source"], resolved["reason"]
    prior = (case.folder / "evaluations.jsonl").read_bytes()
    output = case.render(evidence_dir=source)
    report = output.report.read_text(encoding="utf-8")
    chart = output.plot.read_text(encoding="utf-8")
    label = variant["entry_id"] + " · " + variant["choice"]
    assert "Scenario results by calibration convention" in report and label in chart
    receipts = case.folder / "report_evidence" / "w9" / "reports"
    saved = json.loads(next(receipts.glob("*.json")).read_bytes())
    assessed = next(v for v in saved["variants"] if v["key"] == variant["key"])
    assert assessed["official_estimator"] == "nearest_rank"
    methods = assessed["estimator_comparison"]
    assert {"nearest_rank", "linear"} <= set(methods)
    if conditional:
        for method, assessment in methods.items():
            n, winner = (1, 2) if method == "nearest_rank" else (2, 1)
            assert assessment["coverage"]["feasible"] == n
            assert f"{f2._cell(label)} | {f2._cell(method)} | {n} | 2 |" in report
            for choice in ("recommended", "tac"):
                assert f"<td>{method}</td><td>{choice}</td>" in chart
                assert any(
                    f"| {f2._cell(method)} | {choice} |" in line
                    and f"| {winner} |" in line
                    for line in report.splitlines()
                )
        for mode in ("recommended", "tac"):
            assert assessed["choices"][mode]["status"] == "feasibility_driven_change"
            assert assessed["choices"][mode]["alternative_ids"] == [2]
            assert (
                f"<td>Official (nearest rank)</td><td>{mode}</td>"
                "<td>feasibility_driven_change</td><td>2</td>"
            ) in chart
        assert "Affected near-limit subjects" in chart and native.TEMP in chart
    else:
        assert "<td>All reported conventions</td><td>2</td><td>2</td>" in chart
        assert (
            "<td>Official (nearest rank)</td><td>recommended</td><td>unchanged</td>"
            in chart
        )
        assert "Affected near-limit subjects" not in chart
    case.render()  # replay only from the immutable local W9 receipts
    assert (case.folder / "evaluations.jsonl").read_bytes() == prior


@pytest.mark.parametrize(
    "late_change", ["producer_base_key", "selected_snapshot", "unrelated_invocation"]
)
def test_recheck_only_relevant_c0_claims_at_the_report_commit(
    tmp_path, frozen, monkeypatch, late_change
):
    from .test_pareto_verification import register_snapshot

    case = ReportSearch(tmp_path, frozen, 1)
    root = case.folder.parent.parent
    run = f2.RunFolder(root.parent, root.name)
    before = case.render(presentation_run_id="r-test").report.read_bytes()
    register_snapshot(run, case.settings, "separate-presentation")
    publish = f2._publish

    def interleave(folder, contents, *, validate):
        checks = 0

        def reread():
            nonlocal checks
            checks += 1
            if checks == 2:
                data = run.read_manifest()
                entries = {r["run_id"]: r for r in data["invocations"]}
                if late_change == "producer_base_key":
                    entries["r-test"]["base_key"] = "1" * 64
                elif late_change == "selected_snapshot":
                    entries["separate-presentation"]["settings_sha256"] = "8" * 64
                else:
                    data["invocations"].append({"run_id": "other-ordinary-c0"})
                run.manifest_path.write_text(json.dumps(data), encoding="utf-8")
            return validate()

        return publish(folder, contents, validate=reread)

    monkeypatch.setattr(f2, "_publish", interleave)
    if late_change == "unrelated_invocation":
        out = case.render(presentation_run_id="separate-presentation")
        assert (
            f2.report_status(
                case.folder, presentation_run_id="separate-presentation"
            ).status
            == "current"
        )
        assert (
            f2.report_status(case.folder, presentation_run_id="r-test").status
            == "stale"
        )
        assert "separate-presentation" in out.report.read_text(encoding="utf-8")
        assert "other-ordinary-c0" in {
            r["run_id"] for r in run.read_manifest()["invocations"]
        }
    else:
        with pytest.raises(ValueError):
            case.render(presentation_run_id="separate-presentation")
        assert (case.folder / "report.md").read_bytes() == before
        assert not (case.folder / f2._PENDING).exists()


def test_legacy_sibling_base_row_prevents_unproved_old_root_attribution(
    tmp_path, frozen
):
    from .test_pareto_verification import register_snapshot

    case = ReportSearch(tmp_path, frozen, 1)
    root = case.folder.parent.parent
    run = f2.RunFolder(root.parent, root.name)
    register_snapshot(run, case.settings, "later-search")
    sibling = case.folder.parent / ("8" * 64)
    sibling.mkdir()
    row = copy.deepcopy(case.verification.rows[0])
    row.update(
        run_id="later-search", base_case_id="other-base", manifest_sha256="6" * 64
    )
    Ledger(sibling).append(row)
    with pytest.raises(f2.ReportSourcesUnavailable) as failure:
        case.render()
    assert all(
        "No independently bound historical bytes remain" in i
        for i in failure.value.issues
    )
    assert (
        not (case.folder / "report.md").exists()
        and (case.folder / "pareto_front.json").exists()
    )


@pytest.mark.skipif(
    os.name != "nt", reason="checks the Windows manifest sharing contract"
)
def test_c0_can_replace_its_manifest_while_f2_reads_the_open_generation(
    tmp_path, frozen, monkeypatch
):
    from concurrent.futures import ThreadPoolExecutor
    from contextlib import contextmanager
    from threading import Event, get_ident

    case = ReportSearch(tmp_path, frozen, 1)
    root = case.folder.parent.parent
    writer = f2.RunFolder(root.parent, root.name)
    writer.run_id = "r-test"
    entered = Event()
    reader = get_ident()
    detached_reads = []
    path_open, fdopen = Path.open, os.fdopen

    @contextmanager
    def overlap(file, detached):
        with file:
            detached_reads.append(detached)
            entered.set()
            # The source remains open until the real C0 transaction finishes.
            publication.result(timeout=10)
            yield file

    def path_reader(path, *args, **kwargs):
        file = path_open(path, *args, **kwargs)
        if (
            get_ident() == reader
            and path == writer.manifest_path
            and not entered.is_set()
        ):
            return overlap(file, False)
        return file

    def descriptor_reader(fd, *args, **kwargs):
        file = fdopen(fd, *args, **kwargs)
        if get_ident() == reader and args == ("rb",) and not entered.is_set():
            return overlap(file, True)
        return file

    def publish():
        assert entered.wait(10)
        writer.update_invocation(test_annotation="published during F2 read")

    monkeypatch.setattr(Path, "open", path_reader)
    monkeypatch.setattr(os, "fdopen", descriptor_reader)
    with ThreadPoolExecutor(max_workers=1) as pool:
        publication = pool.submit(publish)
        f2._source_context(case.folder, case.verification)
    assert detached_reads == [True]
    assert (
        writer.read_manifest()["invocations"][0]["test_annotation"]
        == "published during F2 read"
    )
    assert case.render().report.is_file()


@pytest.mark.parametrize("ended", [False, True])
def test_unclassified_c0_replaces_root_before_it_has_a_new_physical_identity(
    tmp_path, frozen, ended
):
    case = ReportSearch(tmp_path, frozen, 1, legacy=True)
    root = case.folder.parent.parent
    run = f2.RunFolder(root.parent, root.name)
    workbook = b"test invocation replacing the root before E1 can record a base"
    run.begin_invocation(
        inputs={},
        workbook_bytes=workbook,
        workbook_sha256=f2._sha(workbook),
        loader_version="inert source fixture",
        run_id="incomplete-physical",
    )
    changed_basis = copy.deepcopy(case.basis)
    changed_basis["property_package"]["note"] = "Source staged after the old search"
    changed_register = copy.deepcopy(case.register)
    changed_register["entries"][0]["statement"] = (
        "A later simulated basis was staged here."
    )
    for name, obj in (
        ("design_basis.json", changed_basis),
        ("modelling_register.json", changed_register),
    ):
        (root / name).write_text(json.dumps(obj), encoding="utf-8")
    if ended:
        run.update_invocation(
            ended="error exit before E1", settings_sha256=case.settings["sha256"]
        )
    before = (case.folder / "pareto_front.json").read_bytes()
    with pytest.raises(f2.ReportSourcesUnavailable) as caught:
        case.render(design_basis=None, register=None)
    assert len(caught.value.issues) == 2
    assert all(
        "No independently bound historical bytes" in issue
        for issue in caught.value.issues
    )
    assert not (case.folder / "report.md").exists()
    assert (case.folder / "pareto_front.json").read_bytes() == before


def test_archived_legacy_sources_remain_available_on_a_frozen_weight_only_presentation(
    tmp_path, frozen
):
    from .test_pareto_verification import register_snapshot

    case = ReportSearch(tmp_path, frozen, 1, legacy=True)
    case.render(presentation_run_id="r-test")
    record_path = case.folder / f2._GENERATION
    original = json.loads(record_path.read_bytes())["generation"]
    ledger = (case.folder / "evaluations.jsonl").read_bytes()
    root = case.folder.parent.parent
    run = f2.RunFolder(root.parent, root.name)
    _change_presentation(case)
    register_snapshot(run, case.settings, "reweight")
    case.render(design_basis=None, register=None, presentation_run_id="reweight")
    updated = json.loads(record_path.read_bytes())["generation"]
    assert original["source_sha256"] == updated["source_sha256"]
    assert original["settings_sha256"] != updated["settings_sha256"]
    assert (
        f2.report_status(case.folder, presentation_run_id="reweight").status
        == "current"
    )
    assert (case.folder / "evaluations.jsonl").read_bytes() == ledger


@pytest.mark.parametrize("changed", ["replaced", "missing", "earlier_receipt"])
def test_report_status_rechecks_original_case_with_intact_delivered_copies(
    tmp_path, frozen, changed
):
    case = ReportSearch(tmp_path, frozen, 1)
    files = case.render()
    subject = case.verification.front[0].subject["eval_id"]
    case_name = f"verified/{subject}.hsc"
    original = case.folder / case_name
    body = original.read_bytes()
    record_path = case.folder / f2._GENERATION
    receipt = json.loads(record_path.read_bytes())
    pins = receipt["generation"]["verified_source_cases"]
    assert pins == case.delivery.observed_cases_sha256 and pins[
        str(subject)
    ] == f2._sha(body)
    if changed == "earlier_receipt":
        # F2 v1 already bound the full F1 index, which carries the original observations.
        receipt["generation"].pop("verified_source_cases")
        receipt["sha256"] = f2._sha(f2._json_content(receipt["generation"]))
        record_path.write_bytes(f2._json_content(receipt))
        assert f2.report_status(case.folder).status == "current"
    archive = {
        p: p.read_bytes()
        for p in (
            files.report,
            files.basis_sheet,
            files.plot,
            files.hv_history,
            case.folder / "pareto_front.json",
            case.folder / f2._GENERATION,
            *(case.folder / filename for filename in case.delivery.files_sha256),
            case.folder / "evaluations.jsonl",
        )
    }
    if changed == "missing":
        original.unlink()
    else:
        original.write_bytes(b"distinct simulated original case")
    state = f2.report_status(case.folder)
    assert state.status == "stale" and case_name in state.detail
    assert state.front_sha256 == state.report_front_sha256
    with pytest.raises(ValueError):
        case.render()
    assert all(p.read_bytes() == prior for p, prior in archive.items())
    original.write_bytes(body)
    assert f2.report_status(case.folder).status == "current"
    case.render()
    # Re-publication upgrades the earlier receipt; every delivered view and case stays identical.
    assert all(
        p.read_bytes() == prior for p, prior in archive.items() if p != record_path
    )
    assert (
        json.loads(record_path.read_bytes())["generation"]["verified_source_cases"]
        == pins
    )


def test_register_only_binding_keeps_its_own_physical_scope_and_full_f2_requirements(
    tmp_path, frozen
):
    from .test_pareto_verification import register_snapshot

    case = ReportSearch(tmp_path, frozen, 1, legacy=True)
    root = case.folder.parent.parent
    (root / "design_basis.json").unlink()
    register_path = root / "modelling_register.json"
    original = register_path.read_bytes()
    required = ("modelling_register.json",)
    sources = f2.bind_report_sources(
        case.folder, case.verification, required_documents=required
    )
    assert sources.register == case.register
    assert set(sources.documents) == set(sources.observed_paths) == set(required)
    assert sources.documents[required[0]]["sha256"] == f2._sha(original)
    assert sources.binding["base_case_id"] == case.verification.base_case_id
    with pytest.raises(f2.ReportSourcesUnavailable, match="design_basis.json"):
        case.render(report_sources=sources, design_basis=None, register=None)
    assert not (case.folder / "report.md").exists()
    run = f2.RunFolder(root.parent, root.name)
    register_snapshot(run, case.settings, "later-without-physical-input-evidence")
    register_path.write_text('{"replacement":true}', encoding="utf-8")
    with pytest.raises(f2.ReportSourcesUnavailable) as missing:
        f2.bind_report_sources(
            case.folder, case.verification, required_documents=required
        )
    assert len(missing.value.issues) == 1 and required[0] in missing.value.issues[0]
    assert (
        missing.value.binding == sources.binding
        and missing.value.anchors == sources.anchors
    )
    assert missing.value.producer_sha256 == {}
    with pytest.raises(f2.ReportError, match="requested"):
        f2.bind_report_sources(
            case.folder,
            case.verification,
            required_documents=required,
            source_paths={"design_basis.json": root / "design_basis.json"},
        )
    with pytest.raises(f2.ReportError, match="requested"):
        f2.bind_report_sources(case.folder, case.verification, required_documents=())


def test_d0_ordinary_stop_leads_with_observed_rule_and_questions_then_frozen_basis(
    tmp_path,
):
    from . import test_completion_run as d0

    folder, session, world, events, args = d0.run(tmp_path, block=d0.bad_tears())
    result = d0.run_d0(session, **args)
    assert result.outcome == "stop_b" and world.calls == [("Close", False)]
    questions = json.loads(result.questions.read_bytes())
    assert questions["stage"] == "D0" and questions["stop"] == "b"
    report = result.report.read_text(encoding="utf-8")
    partial = "## Partial basis and limitations"
    lead, rest = report.split(partial)
    assert "D0" in lead and "stop (b)" in lead
    assert "P4" in lead and "[questions.json](questions.json)" in lead
    assert result.questions == folder.path / "questions.json"
    assert rest.index("Partial evidence frozen by D0") < rest.index("## Done so far")
    assert "## Done so far\n\nPartial evidence frozen by D0." in rest
    assert "Required components" in rest and "Property package requested" in rest
    assert "Benzene" in rest and "SRK" in rest and "P3" in rest
    assert "No verified design or economic comparison" in rest
    assert questions["questions"][0]["id"] in report
    assert not (folder.path / "pareto_front.json").exists()
    inputs = next(
        record
        for name, record in events
        if name == "d0" and record.get("step") == "inputs"
    )
    for published in (
        None,
        {
            "run_name": folder.run_name,
            "run_id": "older",
            "stage": "D0",
            "stop": "b",
            "questions": [],
        },
        '{"stage":"another stage",' + json.dumps(questions)[1:],
    ):
        if published is None:
            result.questions.unlink()
        else:
            result.questions.write_text(
                published if isinstance(published, str) else json.dumps(published),
                encoding="utf8",
            )
        unattested = d0.completion_run.stop_report(
            run_name=folder.run_name,
            run_id=d0.RUN_ID,
            preflight=result.preflight,
            done={"inputs": inputs, "basis_change": None, "close": result.close},
            written="fixture",
            questions_path=result.questions,
        )
        assert "does not confirm a published questions file" in unattested
        assert "[questions.json](questions.json)" not in unattested


def _successive_d0_stops(tmp_path):
    from . import test_completion_run as d0

    folder, session, _, _, args = d0.run(tmp_path, block=d0.bad_tears())
    first = d0.run_d0(session, **args)

    def stop_again(run_id="second-stop"):
        second_session, _ = d0.standin_session(opened=False, unaddable=["Benzene"])
        return d0.run_d0(
            second_session,
            **{**args, "run_id": run_id, "block": d0.load_json(d0.TRACKED)},
        )

    return folder, first, stop_again


@pytest.mark.parametrize("held_file", ["report", "questions"])
def test_d0_publishes_a_matching_pair_after_a_reader_releases_it(
    tmp_path, monkeypatch, held_file
):
    folder, first, stop_again = _successive_d0_stops(tmp_path)
    files = (first.questions, first.report)
    previous = {file: file.read_bytes() for file in files}
    held = getattr(first, held_file)
    with held.open("rb") as reader, monkeypatch.context() as gate:
        if os.name != "nt":
            # Windows' default reader withholds delete sharing. POSIX allows rename.
            rename = os.replace

            def refuse_held(source, target):
                if held in (Path(source), Path(target)):
                    raise PermissionError("reader withholds delete sharing")
                return rename(source, target)

            gate.setattr(os, "replace", refuse_held)
        with pytest.raises(PermissionError):
            stop_again()
        assert reader.read() == previous[held]
        assert {file: file.read_bytes() for file in files} == previous
    second = stop_again()
    assert (second.questions, second.report) == files
    questions = json.loads(second.questions.read_bytes())
    report = second.report.read_text(encoding="utf-8")
    assert (
        questions["run_id"] == "second-stop"
        and questions["questions"][0]["preflight"] == "P3"
    )
    assert (
        "- run_id: `second-stop`" in report and "reported a failure for P3." in report
    )
    assert "[questions.json](questions.json)" in report
    assert not (folder.path / "d0").exists()


@pytest.mark.parametrize("prior_pair", [True, False])
def test_d0_rolls_back_if_the_final_report_rename_fails(
    tmp_path, monkeypatch, prior_pair
):
    folder, first, stop_again = _successive_d0_stops(tmp_path)
    if not prior_pair:
        first.questions.unlink()
        first.report.unlink()
    snapshot = {
        p: p.read_bytes() if p.exists() else None
        for p in (first.questions, first.report)
    }
    rename = os.replace

    def fail_new_report(source, target):
        if Path(source).name == "report.md" and Path(target) == first.report:
            assert not first.report.exists()
            assert json.loads(first.questions.read_bytes())["run_id"] == "second-stop"
            raise OSError("injected final report publication failure")
        return rename(source, target)

    with monkeypatch.context() as gate:
        gate.setattr(os, "replace", fail_new_report)
        with pytest.raises(OSError, match="injected final report publication failure"):
            stop_again()
    assert {p: p.read_bytes() if p.exists() else None for p in snapshot} == snapshot
    assert not tuple(folder.path.glob(".d0-stop-*"))
    assert stop_again().outcome == "stop_b"


def test_d0_recovers_an_interrupted_pair_before_rendering_again(tmp_path, monkeypatch):
    from sketch2sim.optim import completion_run as d0

    folder, first, stop_again = _successive_d0_stops(tmp_path)
    old_questions, old_report = first.questions.read_bytes(), first.report.read_bytes()
    rename = os.replace

    def interrupted(source, target):
        if Path(source).name == "report.md" and Path(target) == first.report:
            raise OSError("interrupted before final report")
        if (
            Path(source).name == "questions.json.old"
            and Path(target) == first.questions
        ):
            raise PermissionError("cannot restore original questions yet")
        return rename(source, target)

    with monkeypatch.context() as gate:
        gate.setattr(os, "replace", interrupted)
        with pytest.raises(PermissionError, match="cannot restore"):
            stop_again()
    assert json.loads(first.questions.read_bytes())["run_id"] == "second-stop"
    assert not first.report.exists()
    assert (folder.path / d0._STOP_PENDING).is_dir()

    def stop_at_new_render(**kwargs):
        assert first.questions.read_bytes() == old_questions
        assert first.report.read_bytes() == old_report
        raise RuntimeError("checked recovered original pair")

    with monkeypatch.context() as gate:
        gate.setattr(d0, "stop_report", stop_at_new_render)
        with pytest.raises(RuntimeError, match="checked recovered original pair"):
            stop_again()
    assert not tuple(folder.path.glob(".d0-stop-*"))
    assert stop_again().outcome == "stop_b"


def test_d0_serializes_stopped_report_publishers(tmp_path, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event

    from sketch2sim.optim import completion_run as d0

    folder, first, stop_again = _successive_d0_stops(tmp_path)
    first_questions = Event()
    second_entered = Event()
    release = Event()
    rename, transaction = os.replace, d0.RunFolder.manifest_transaction

    def register_entry(owner):
        if first_questions.is_set():
            second_entered.set()
        return transaction(owner)

    def pause_after_first_questions(source, target):
        result = rename(source, target)
        if Path(target) == first.questions and not first_questions.is_set():
            first_questions.set()
            assert release.wait(5)
        return result

    monkeypatch.setattr(os, "replace", pause_after_first_questions)
    monkeypatch.setattr(d0.RunFolder, "manifest_transaction", register_entry)
    with ThreadPoolExecutor(max_workers=2) as pool:
        first_writer = pool.submit(stop_again, "writer-one")
        try:
            assert first_questions.wait(5)
            second_writer = pool.submit(stop_again, "writer-two")
            assert second_entered.wait(5)
            assert not first.report.exists()
            assert json.loads(first.questions.read_bytes())["run_id"] == "writer-one"
        finally:
            release.set()
        assert (
            first_writer.result().outcome == second_writer.result().outcome == "stop_b"
        )
    assert json.loads(first.questions.read_bytes())["run_id"] == "writer-two"
    assert "- run_id: `writer-two`" in first.report.read_text(encoding="utf-8")
    assert not tuple(folder.path.glob(".d0-stop-*"))


def test_actual_report_names_weight_convention_and_arithmetic_coverage(
    tmp_path, frozen
):
    case = ReportSearch(tmp_path, frozen, 2)
    report = case.render().report.read_text(encoding="utf-8")
    assert "Workbook weights and recommendation rule" in report
    assert case.delivery.selection["weight_convention"] in report
    for name, value in case.delivery.selection["weights"].items():
        assert f"| {f2._cell(f2.LABELS[name])} | {f2._cell(value)} |" in report
    assert "Economic materiality remains unresolved" in report
    assert (
        "Linear interpolation changed no front membership or near-limit mark." in report
    )
    assert "Alternative cohort spread" in report and "Nominal cohort spread" in report
    assert "kg CO₂e per tonne of Benzene" in report
    assert "Candidate choice" in report and "not testable" in report
    for entry in (
        "free temperature",
        "pressure-dependent temperature",
        "W12/luyben_2002",
        "W12/luyben_tyreus_luyben_1999",
        "W12/turton_table_23_1",
    ):
        assert any(
            f2._cell(entry) in line and "not testable" in line
            for line in report.splitlines()
        )
    assert any(
        "40 segments per bed" in line and "unassessed" in line
        for line in report.splitlines()
    )
    assert not any(
        "40 segments per bed" in line and "not testable" in line
        for line in report.splitlines()
    )


def test_regular_report_lists_every_linear_only_subject_and_affected_objective(
    tmp_path, frozen
):
    def reported(row):
        idx = row["eval_id"]
        if row["origin"] in f2.SEARCH_ORIGINS and idx in (1, 2, 3):
            row["metrics"].update(dict.fromkeys(f2.OBJECTIVES, 1.0 + (idx - 1) / 8))
        if row["origin"] == "eps_pair" and row["verifies"] == 1:
            for key in f2.OBJECTIVES:
                row["metrics"][key] += 10.0

    case = ReportSearch(tmp_path, frozen, 3, transform=reported)
    changed = case.delivery.selection["estimator_disclosure"]["differences"]
    assert [row["eval_id"] for row in changed] == [2, 3]
    assert [p["eval_id"] for p in case.delivery.points] == [1]
    report = case.render().report.read_text(encoding="utf-8")
    for row in changed:
        assert row["affected_objectives"] == sorted(f2.OBJECTIVES)
        rendered = f"| {row['eval_id']} | no | dominated | none | yes | verified\\_front | none | {f2._cell(row['affected_objectives'])} | none |"
        assert rendered in report
    assert "Nearest-rank 95th percentile" in report and "20 usable pairs" in report
    assert "Linear interpolation changed no front membership" not in report


def _inventory_study(source_dir, evidence_dir, report, variant, study, estimate):
    from sketch2sim.optim.scenario_evidence import accept_materiality_study
    from sketch2sim.optim.scenario_materiality import materiality_basis
    from sketch2sim.optim.settings.loader import canonical_json

    source_dir.mkdir()
    raw, estimate_bytes = canonical_json(study), canonical_json(estimate)
    inventory = canonical_json(
        {
            "kind": "w9_paired_uncertainty_inventory",
            "producer": "Synthetic estimate custodian",
            "search_id": report["search_id"],
            "variant_key": variant["key"],
            "study_sha256": f2._sha(raw),
            "estimate_sha256": f2._sha(estimate_bytes),
            "basis_sha256": materiality_basis(
                {**report, "estimate_basis": estimate}, variant
            ),
        }
    )
    for name, data in (
        ("w9_study_inventory.json", inventory),
        ("w9_paired_study.json", raw),
        ("w9_estimate.json", estimate_bytes),
    ):
        (source_dir / name).write_bytes(data)
    inventory_pin = f2._sha(inventory)
    accept_materiality_study(
        evidence_dir, report, variant, root=source_dir, inventory_sha256=inventory_pin
    )
    return inventory_pin, f2._sha(raw)


@pytest.mark.parametrize("third_bound", [3, 0])
def test_report_keeps_paired_reversal_separate_from_complete_cohort_reranking(
    materiality_example,  # noqa: F811 - shared guarded W9 fixture
    tmp_path,
    third_bound,
):
    from sketch2sim.optim.scenario_evidence import scenario_report

    from .test_scenario_materiality import study_for

    initial, original = materiality_example
    inventory_pin, expected = _inventory_study(
        tmp_path / "independent-study-custodian",
        tmp_path,
        initial,
        original,
        study_for(initial, original, half_width=third_bound),
        initial["estimate_basis"],
    )
    frame, inputs = initial["frame"], initial["custody"]
    presentation = scenario_report(
        points=inputs["verified_population"],
        verify_rows=inputs["verify_rows"],
        case_hashes=inputs["verified_files"],
        register=inputs["register"],
        recommended_ids=frame["recommended"],
        tac_minimal_ids=frame["tac_minimal"],
        ideal=frame["ideal"],
        nadir=frame["nadir"],
        weights=frame["weights"],
        evidence_dir=tmp_path,
        search_id=initial["search_id"],
        epsilon=initial["epsilon"],
    )
    variant = next(v for v in presentation["variants"] if v["key"] == original["key"])
    assert variant["materiality"]["study_sha256"] == expected, (
        variant["materiality"]["selections"]["tac"]["missing"],
        list(presentation["custody"]["materiality_sources"]),
        presentation.get("estimate_basis") == initial.get("estimate_basis"),
        variant["cells"] == original["cells"],
        presentation["frame"] == initial["frame"],
        presentation["cohort"] == initial["cohort"],
    )
    source = presentation["custody"]["materiality_sources"].pop(variant["key"])
    with pytest.raises(f2.ReportError, match="qualified study"):
        f2._qualify_scenarios(presentation)
    presentation["custody"]["materiality_sources"][variant["key"]] = source
    f2._qualify_scenarios(presentation)
    text = f2._scenario_section(presentation, "isolated-receipt.json")
    assert "stand-in common contracted quote" in text and inventory_pin in text
    false_estimate = copy.deepcopy(presentation)
    selected = next(v for v in false_estimate["variants"] if v["key"] == variant["key"])
    selected["materiality"]["custody"]["estimate_sha256"] = f2._sha(
        b"different estimate"
    )
    with pytest.raises(f2.ReportError, match="qualified study"):
        f2._qualify_scenarios(false_estimate)
    stale = copy.deepcopy(presentation)
    stale["frame"]["weights"]["opex_MUSD_y"] = 2
    with pytest.raises(f2.ReportError, match="bound to this report generation"):
        f2._qualify_scenarios(stale)
    variant["materiality"]["evidence"] = None
    with pytest.raises(f2.ReportError, match="qualified study"):
        f2._qualify_scenarios(presentation)
    assert (
        expected in text
        and "robust reversal" in text
        and "Admissible joint setting" in text
    )
    label = f2._cell(variant["entry_id"] + " · " + variant["choice"])
    if third_bound:
        assert (
            f"| {label} | tac | unresolved | 1, 3 | 2, 3 | {{1}} or {{3}} | {{2}} or {{3}} |"
            in text
        )
        assert f"| {label} | tac | low | {{3}} | {{3}} |" in text
        assert f"| {label} | tac | robust change |" not in text
    else:
        assert (
            f"| {label} | tac | robust change | 1 | 2 | {{1}} | {{2}} | 2 | 1 |" in text
        )


def test_cold_negative_slack_keeps_its_sign_and_units_at_zero_official_width(
    tmp_path, frozen
):
    def signed(row):
        if row.get("verifies") == 1 and row["origin"] in ("eps_pair", "verify"):
            gate = row["gate"]
            name = next(iter(gate["slacks"]))
            if row["origin"] == "eps_pair":
                gate["slacks"][name] += 10.0
                gate["scaled_slacks"][name] += 1.0
            else:
                gate["slacks"][name] = -0.2
                gate["scaled_slacks"][name] = -0.02

    case = ReportSearch(tmp_path, frozen, 1, transform=signed)
    changed = case.verification.estimator_disclosure["differences"]
    assert len(changed) == 1 and changed[0]["eval_id"] == 1
    assert (
        not changed[0]["nearest_rank"]["on_front"] and changed[0]["linear"]["on_front"]
    )
    constraint = changed[0]["affected_constraints"][0]
    native = case.verification.epsilon_g_units[constraint]
    assert native["value"] == 0
    row = next(
        r
        for r in case.verification.rows
        if r["origin"] == "verify" and r["verifies"] == 1
    )
    text = case.render().report.read_text(encoding="utf-8")
    assert (
        f"| 1 | {row['eval_id']} | {f2._cell(constraint)} | -0.2 | {f2._cell(native['unit'])} | -0.02 | 0 | 0 |"
        in text
    )


def test_report_and_basis_show_the_estimate_bound_to_the_stored_study(tmp_path, frozen):
    from sketch2sim.optim.scenario_materiality import materiality_basis
    from sketch2sim.optim.settings.loader import canonical_json

    case = ReportSearch(tmp_path, frozen, 2)
    case.render()
    evidence_dir = case.folder / "report_evidence"
    receipt = next((evidence_dir / "w9" / "reports").glob("*.json"))
    baseline = json.loads(receipt.read_bytes())
    variant = next(
        v for v in baseline["variants"] if v["recognized"] and v["route"] == "E2"
    )
    estimate = {
        "estimate_class": "Synthetic archived estimate class",
        "scope": "The two inert test subjects",
        "cost_basis": "Synthetic purchased equipment, USD",
        "calendar_basis": "2024",
        "maturity": "Stand-in equipment quotation",
        "source": "Original stand-in estimate source",
        "evidence": "Guarded fixture",
        "accuracy_bounds": {"lower_pct": -13, "upper_pct": 19},
        "status": "verified",
    }
    estimate["applicability"] = {
        "search_id": case.identity.search_id,
        "register_sha256": f2._sha(canonical_json(case.register)),
        "currency": "USD",
        "cost_year": case.delivery.points[0]["derived"]["annualization"]["cost_year"],
        "cost_scope": "capital",
        **{
            key: estimate[key]
            for key in ("scope", "cost_basis", "calendar_basis", "maturity")
        },
        "source": "Stand-in estimate header naming the registered physical search",
    }
    context = {**baseline, "estimate_basis": estimate}
    basis_pin = materiality_basis(context, variant)
    _inventory_study(
        tmp_path / "independent-estimate-custodian",
        evidence_dir,
        baseline,
        variant,
        {"basis_sha256": basis_pin},
        estimate,
    )
    before = (case.folder / "evaluations.jsonl").read_bytes()
    output = case.render()
    for file in (output.report, output.basis_sheet):
        text = file.read_text(encoding="utf-8")
        assert "Synthetic archived estimate class" in text
        assert "Lower accuracy bound (%) | -13" in text
        assert "Upper accuracy bound (%) | 19" in text
        assert (
            "The applicable estimate class and its accuracy band have not been established"
            not in text
        )
    assert "robust change" not in output.report.read_text(encoding="utf-8")
    assert (case.folder / "evaluations.jsonl").read_bytes() == before


@pytest.mark.parametrize(
    "register_case",
    [
        "representative",
        "historical",
        "gap_source",
        "row_digest",
        "wrong_ratio",
        "hydraulic_source",
        "qualified_staging",
    ],
)
def test_reactor_shell_pair_survives_missing_plant_capex_and_no_front(
    tmp_path, register_case
):
    from tools.optim.build_settings_template import build

    from .conftest import fill_run

    workbook = tmp_path / "full_study.xlsx"
    build(workbook, cs4_full_study=True)
    settings = load_settings(fill_run(workbook, run_name="cs4_full_study")).data
    settings["sha256"] = settings_sha256(settings)
    key = "costing_gap:R-101:shell_allowance"
    register = json.loads((FIX / "modelling_register.json").read_bytes())
    if register_case == "qualified_staging":
        source = (
            FIX.parents[3]
            / "logs/codex_work/reviews/cs4_qualification_register/modelling_register.json"
        )
        if not source.is_file():
            pytest.skip(
                "additional integration case requires the locally staged qualification register"
            )
        raw_register = source.read_bytes()
        assert (
            hashlib.sha256(raw_register).hexdigest()
            == "14dce34fb0e046eb7a79ffeda0cba298413890a2822f78feacc899f83fbc6e81"
        )
        register = json.loads(raw_register)
        assert len(register["entries"]) == 25
    else:
        if register_case != "historical":
            gap_row = {
                "id": "costing_gap:R-101:shell_allowance",
                "class": "costing_gap",
                "object": "R-101",
                "statement": "The nominal shell price covers the scaled packed-bed volume. It omits the volume of the heads, supports and interbed quench space. Each eligible shell price carries a separate estimate using the reference overall-to-bed length ratio.",
                "source": "Haochen, 1 December 2026, part 4. Turton et al., 4th ed., Table 1.7 gives 14.2 m overall and 10 m of bed. Plan A2 defines the nominal volume.",
                "alternatives": [],
            }
            if register_case == "gap_source":
                gap_row["source"] = "A source for a different equipment class."
            register["entries"].append(gap_row)
            bed = next(
                e
                for e in register["entries"]
                if e["id"] == "representation:R-101:two_beds"
            )
            bed["statement"] += (
                " "
                + "The model imposes 50 kPa pressure drop on each bed. Scaling the diameter holds superficial velocity and bed length within a fixed operating point. The pressure drop has no independent verification against packed-bed hydraulics over the study’s bed lengths, compositions and quench rates."
            )
            bed["source"] += " " + (
                "Accepted Run 6 specification, runs/m1_cs4/d1/20261130T202437Z-d2037d/spec_manifest.json. Run 6 saved and reopened pressure profiles, C:/work/S2S_codex_work/runs/x2_run6_20261130T202437825/producer_report.json and reopened_report.json. Haochen, 1 December 2026, part 4."
                if register_case != "hydraulic_source"
                else "Unsupported hydraulic citation."
            )
        else:
            assert len(register["entries"]) == 13
        raw_register = (
            json.dumps(register, ensure_ascii=False, indent=2).encode() + b"\n"
        )
    nominal = {
        "volume_m3": 52.5,
        "indexed_purchased_MUSD": 0.3,
        "bare_module_MUSD": 4.25,
        "base_bare_module_MUSD": 1.71,
        "total_module_contribution_MUSD": 5.1,
        "incremental_contingency_and_fees_MUSD": 0.85,
        "missing": [],
    }
    alternate = {k: None for k in nominal}
    alternate.update(
        volume_m3=74.55, missing=["Synthetic allowance lies outside its fit."]
    )

    def inject(row):
        if row["origin"] == "verify":
            (search,) = tmp_path.glob("*/search/*/search.json")
            point = {
                "search_id": search.parent.name,
                "eval_id": row["eval_id"],
                "run_id": row["run_id"],
                "attempt_id": "1" * 32,
            }
            row["raw"] = {
                "costing_scale_factor": row["scale_factor"],
                "costing_point": point,
            }
            row["metrics"]["capex_MUSD"] = None
            basis = {
                "nominal": nominal,
                "overall_length_allowance": alternate,
                "overall_to_bed_length_ratio": 1.43
                if register_case == "wrong_ratio"
                else 1.42,
                "costing_gap": key,
                "omission": "Nominal omits the heads and interbed quench space.",
                "model_limitation": "The imposed 50 kPa drop per bed lacks hydraulic verification.",
            }
            row["e2_breakdown"].update(
                costing_factors={"R-101": {"volume_bases": basis}},
                costing_scale_factor=row["scale_factor"],
                costing_point=point,
                modelling_register_sha256=(
                    "0" * 64
                    if register_case == "row_digest"
                    else hashlib.sha256(raw_register).hexdigest()
                ),
            )

    case = ReportSearch(tmp_path, settings, 1, transform=inject, register=register)
    from .test_capex_gap_reporting import freeze_original_register

    freeze_original_register(case, case.register, raw=raw_register)
    assert not case.verification.front
    if register_case == "row_digest":
        with pytest.raises(f2.ReportError, match="different modelling register"):
            case.render()
        return
    if register_case == "representative":
        for field, value in (("class", "representation"), ("object", "T-101")):
            altered = copy.deepcopy(register)
            next(e for e in altered["entries"] if e["id"] == key)[field] = value
            assert f2._shell_register_evidence(altered)[0] is None
    outputs = case.render()
    for path in (outputs.report, outputs.basis_sheet):
        body = path.read_text(encoding="utf-8")
        shell = body.split("## R-101 shell costing", 1)[1].split("\n## ", 1)[0]
        priced_comparison = register_case not in (
            "historical",
            "gap_source",
            "wrong_ratio",
        )
        hydraulic_source = register_case not in ("historical", "hydraulic_source")
        assert ("| Source volume (m³) | 52.5 | 74.55 |" in shell) == priced_comparison
        assert (
            "| Source volume (m³) | 52.5 | unavailable |" in shell
        ) != priced_comparison
        assert "| Installed bare-module cost (MUSD) | 4.25 | unavailable |" in body
        assert "| Reference bare-module cost (MUSD) | 1.71 | unavailable |" in body
        assert (
            "| Incremental contingency and fees (MUSD) | 0.85 | unavailable |" in body
        )
        assert (f2._cell(key) in shell) == priced_comparison
        assert (
            "Synthetic allowance lies outside its fit." in shell
        ) == priced_comparison
        assert ("Table 1.7 gives 14.2 m overall" in shell) == priced_comparison
        assert ("Reference-length comparison withheld" in shell) != priced_comparison
        assert (
            "no independent verification against packed-bed hydraulics" in shell
        ) == hydraulic_source
        assert (f2._cell("reopened_report.json") in shell) == hydraulic_source
