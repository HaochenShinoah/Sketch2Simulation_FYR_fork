"""The trial's sheets of amendment 199 (199.2, item 4; 199.4, item 6), under
``tests/optim/data/limit23_trial/``: for each of the counts 150 (``above``) and 5
(``below``), a copy of Oracle 3's ``answers.json``, ``source.json`` and ``drawing.json`` in
which the column T-101 gives its stage count as theoretical stages. Its feed stage and its
condenser type stay "not given".

What changes from Oracle 3's files, and nothing else:
- ``source.json``: the case label; one line classed specification for the count, marked
  ``"reading": "user"`` as ``ANSWERS_FORMAT.md`` asks for a value that no published source
  prints (a reading line is not printed, so the drawing does not change); the count's entry
  leaves ``not_given``.
- ``answers.json``: the case label; the column's ``stages`` as an entry with source
  ``answer`` naming that line and ``stage_basis`` ``"theoretical"`` (the source line carries
  no basis: ``run_case.answer_problems`` does not compare it); ``source_sheet_sha256``, the
  SHA-256 of the new ``source.json``.
- ``drawing.json``, which the chain's freeze check of a development case reads beside the
  source sheet: the case label and the SHA-256 of the new ``source.json``. The images are
  Oracle 3's own."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from sketch2sim.optim.agents import basis_agent as ba
from sketch2sim.optim.spec_loop.answers import check_lines, load_answers
from tests.optim import c_r_helpers as helpers

REPO = Path(__file__).resolve().parents[2]
ORACLE3 = REPO / "docs" / "optimization" / "sprint" / "dev_cases" / "oracle3"
TRIAL = Path(__file__).resolve().parent / "data" / "limit23_trial"
COUNTS = {"above": 150, "below": 5}
TRAYS = {  # the tray section by the chain's own conversion: total, then partial condenser
    "above": (149, 148),
    "below": (4, 3),
}


def read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.mark.parametrize("name", COUNTS)
def test_the_trial_sheets_are_oracle3s_with_the_count_alone(name):
    count, case, folder = COUNTS[name], f"oracle3_limit23_{name}", TRIAL / name
    digest = sha256(folder / "source.json")

    source = read(ORACLE3 / "source.json")
    source["case"] = case
    source["values"].append(
        {
            "id": "user_t101_stages",
            "quantity": "stage_count",
            "place": {"kind": "column", "label": "T-101"},
            "class": "specification",
            "value": count,
            "unit": "",
            "reading": "user",
        }
    )
    source["not_given"] = [e for e in source["not_given"] if e["quantity"] != "stage_count"]
    assert read(folder / "source.json") == source

    answers = read(ORACLE3 / "answers.json")
    answers.update(case=case, source_sheet_sha256=digest)
    answers["columns"][0]["stages"] = {
        "id": "a22",
        "quantity": "stage_count",
        "location": {"kind": "column", "label": "T-101"},
        "value": count,
        "unit": "",
        "stage_basis": "theoretical",
        "source": "answer",
        "source_ref": "user_t101_stages",
    }
    trial = read(folder / "answers.json")
    assert trial == answers
    assert (trial["columns"][0]["feed_stage"], trial["columns"][0]["condenser_type"]) == ("not given", "not given")

    drawing = read(ORACLE3 / "drawing.json")
    drawing["case"] = case
    drawing["source_sheet"]["sha256"] = digest
    assert read(folder / "drawing.json") == drawing


@pytest.mark.parametrize("name", COUNTS)
def test_the_chain_checks_and_loads_the_trial_sheets(name):
    case, folder = f"oracle3_limit23_{name}", TRIAL / name
    run_case = helpers.load_run_case()
    sheet, source = read(folder / "answers.json"), read(folder / "source.json")
    assert run_case.answer_problems(sheet, source, sha256(folder / "source.json"), case) == []
    assert run_case.CASE_LABEL.fullmatch(case)
    # the freeze check of a development case: drawing.json beside the source sheet holds the
    # image's SHA-256 under "images" and the source sheet's under "source_sheet"
    drawing = read(folder / "drawing.json")
    assert sha256(ORACLE3 / "oracle3_clean.png") in set(run_case._strings(drawing.get("images")))
    assert drawing["source_sheet"]["sha256"] == sha256(folder / "source.json")
    # the builder's own loader (spec_loop/answers.py), as the chain's loader stage runs it
    assert check_lines(folder / "answers.json") == []
    assert load_answers(folder / "answers.json").data["case"] == case


@pytest.mark.parametrize("name", COUNTS)
@pytest.mark.parametrize("partial", [False, True], ids=["total", "partial"])
def test_copy_from_sheet_takes_the_trial_count_with_the_real_seam(name, partial):
    seam = ba.load_seam()
    sheet = ba.load_sheet(TRIAL / name / "answers.json")
    record = SimpleNamespace(graph=SimpleNamespace(units={"T-101": "T-101"}), built_names={})
    copied = ba.copy_from_sheet(sheet, record, "T-101", seam, partial)
    count = COUNTS[name]
    assert not seam.stage_range[0] <= count <= seam.stage_range[1]  # outside the agent's range
    assert (copied.package, copied.feed_stage, copied.basis) == (None, None, "theoretical")
    assert {k: copied.stages[k] for k in ("what", "value", "source", "call_id")} == {
        "what": "column.T-101.stages",
        "value": count,
        "source": "answer",
        "call_id": None,
    }
    assert copied.stages["reason"] == "given by the sheet (answers.json, entry a22)"
    assert ba.tray_section(seam, count, copied.basis, partial) == TRAYS[name][partial]


def test_the_trial_sheets_leave_oracle3s_files_unchanged():
    """The trial's copies are new files: Oracle 3's own sheets still tie to each other."""
    source = ORACLE3 / "source.json"
    assert read(ORACLE3 / "answers.json")["source_sheet_sha256"] == sha256(source)
    assert read(ORACLE3 / "drawing.json")["source_sheet"]["sha256"] == sha256(source)
    assert read(ORACLE3 / "answers.json")["columns"][0]["stages"] == "not given"
