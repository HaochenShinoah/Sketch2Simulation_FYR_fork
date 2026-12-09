from __future__ import annotations

import json

from sketch2sim.optim.spec_loop import __main__ as command

from . import b_s1_helpers as helpers
from .test_spec_loop_stage import ORACLE2, _log, chain  # noqa: F401 - the fixture


def test_a_claim_that_cannot_validate_stops_the_stage_before_its_first_round(  # noqa: F811
    chain, tmp_path
):
    top = next(s for _, s, role in helpers.COLUMN_PRODUCTS if role == "distillate")
    assert any(stream == top for _, stream, port in helpers.CONNECTIONS if port.endswith("_in"))
    name = helpers.NAMES[top]  # the crop's column top product, fed on to another unit
    data = json.loads((ORACLE2 / "answers.json").read_text(encoding="utf-8"))
    data["product"]["stream"] = name
    data["product"]["purity"]["location"] = {
        **data["product"]["purity"]["location"],
        "label": name,
    }
    path = tmp_path / "moved_product" / "answers.json"
    path.parent.mkdir()
    path.write_text(json.dumps(data, indent=1), encoding="utf-8")
    argv = list(chain.argv)
    argv[argv.index("--answers") + 1] = str(path)

    code = command.main([*argv, "--stage", "loop"], hooks=chain.hooks)

    log = _log(chain.folder)
    assert code == command.EXIT["named_stop"], log[-6:]
    stop = json.loads((chain.folder / "questions.json").read_text(encoding="utf-8"))
    assert stop["stop"] == "gate_inputs_invalid"
    assert "is not among the products" in stop["message"]
    # before the first round: no value written, no pass tested
    out = next((chain.folder / "loop").glob("*/work.hsc")).parent
    assert not (out / "write_log.jsonl").exists()
    assert not [e for e in log if e["event"] == "pass_test"]
