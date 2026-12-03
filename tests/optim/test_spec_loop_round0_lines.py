"""NG1 (a)'s reading of round 0 (``TIMELINE.md``, section 2, row NG1; amendment 12,
12.2, item 1): every line of part ``round0`` of ``write_log.jsonl`` reads ``ok`` and
``read_back_ok`` true. The column's preparation (``stage.prepare_column``: the
iteration cap, for a partial condenser the add of its temperature's specification and
its stage, and the switch-offs, by rule) runs inside round 0's action, so that a reset
to the checkpoint d0 repeats it; its lines are written under part ``column``, round 0,
as on Wednesday's run. The add is a call that writes no value (``read_back_ok`` null
by design, 12.2, item 1.3; ``test_spec_loop_stage.py`` holds its test), so it is no
line of part ``round0`` (B-S1's request 4, option (a)). The stand-ins' columns already
hold the specification, so the add itself is not written here. Made-up cases; no
HYSYS, no model call."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from sketch2sim.optim.spec_loop import __main__ as command
from sketch2sim.optim.spec_loop import stage

from .test_spec_loop_general_case import CONDENSER_GOAL_C, neutral_chain
from .test_spec_loop_stage import _log, chain  # noqa: F401 - the stage's fixture
from .test_spec_loop_web_step import CONDENSER, ESTIMATE, SLOT, Harness, _web_run

LABELS = ("part", "round_", "by", "call_id")


@pytest.fixture
def neutral(tmp_path):
    return neutral_chain(tmp_path)


def _write_log(out: Path) -> list[dict]:
    text = (out / "write_log.jsonl").read_text(encoding="utf-8")
    return [json.loads(x) for x in text.splitlines() if x.strip()]


def _preparations(monkeypatch) -> list[dict]:
    """Each run of ``prepare_column``: the labels it was given and the door's sequence
    numbers of its lines."""
    runs: list[dict] = []
    real = stage.prepare_column

    def recording(*args, **kwargs):
        door = kwargs["door"]
        first = door.seq + 1
        out = real(*args, **kwargs)
        runs.append(
            {"seqs": range(first, door.seq + 1), **{k: kwargs.get(k) for k in LABELS}}
        )
        return out

    monkeypatch.setattr(stage, "prepare_column", recording)
    return runs


def _crop_run(crop) -> Path:
    code = command.main([*crop.argv, "--stage", "loop"], hooks=crop.hooks)
    assert code == command.EXIT["ok"], _log(crop.folder)[-6:]
    return next((crop.folder / "loop").glob("*/write_log.jsonl")).parent


def _neutral_run(neutral, tmp_path) -> Path:
    harness = Harness(
        estimates={SLOT: (ESTIMATE, "kPa"), CONDENSER: (CONDENSER_GOAL_C, "C")}
    )
    code, out, _ = _web_run(neutral, tmp_path, harness, web=False)
    assert code == command.EXIT["ok"]
    return out


def _not_read_back(lines: list[dict]) -> list[tuple]:
    return [
        (w["seq"], w["member"], w["read_back_ok"])
        for w in lines
        if w["part"] == "round0" and not (w["ok"] and w["read_back_ok"] is True)
    ]


def test_every_line_of_part_round0_reads_ok_and_read_back_ok_true(
    chain,  # noqa: F811 - the stage's fixture
):
    """The gate's words, on a total condenser (the crop)."""
    lines = _write_log(_crop_run(chain))
    assert any(w["part"] == "round0" for w in lines)
    assert _not_read_back(lines) == []


def test_every_line_of_part_round0_reads_ok_and_read_back_ok_true_partial(
    neutral, tmp_path
):
    """The gate's words, on a partial condenser."""
    lines = _write_log(_neutral_run(neutral, tmp_path))
    assert any(w["part"] == "round0" for w in lines)
    assert _not_read_back(lines) == []


def test_round_0s_preparation_of_the_column_is_written_under_part_column(
    neutral, tmp_path, monkeypatch
):
    """Round 0's action prepares the column first; its lines carry part ``column``,
    round 0, by rule and no call id, as on Wednesday's run; round 0's values follow
    under part ``round0``."""
    runs = _preparations(monkeypatch)
    lines = {w["seq"]: w for w in _write_log(_neutral_run(neutral, tmp_path))}
    first = runs[0]
    assert (first["part"], first["round_"], first["by"]) == ("column", 0, None)
    prepared = [lines[s] for s in first["seqs"]]
    assert prepared and {
        (w["part"], w["round"], w["by"], w["call_id"]) for w in prepared
    } == {("column", 0, "rule", None)}
    after = [w for s, w in lines.items() if s > first["seqs"].stop - 1]
    assert after[0]["part"] == "round0" and after[0]["by"] == "builder"
