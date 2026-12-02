"""The real agents A1, A2 and A3 through A-S1's launcher on the stand-in (brief B-S2
section 4, step 5; the skeleton path, a bench test: the skeleton is given).

One stand-in launcher run (A-S1's ``Case`` on the fake backend) with ``--agents on``,
B-S2's own A1, A2 and A3 behind A-S1's seam and the fake model ``ObedientModel``; A4 is
A-S1's stub. The test needs A-S1's launcher with its agent seam and its stand-in helpers,
which reach this branch with the merges: until then it is skipped. A-S3's ``e4_chooser``
hook and its observer are used where they are on the tree, else A-S1's test-only shims.
"""

from __future__ import annotations

import dataclasses
import json

import pytest

rs = pytest.importorskip("sketch2sim.optim.run_search")
if not hasattr(rs, "default_agent_hooks"):
    pytest.skip("A-S1's agent seam is not on this tree", allow_module_level=True)
t_rs = pytest.importorskip("tests.optim.test_run_search")

from sketch2sim.optim.agents import _harness as h  # noqa: E402
from sketch2sim.optim.agents import a1_variables as a1  # noqa: E402
from sketch2sim.optim.agents import a3_tradeoff as a3  # noqa: E402
from sketch2sim.optim.evaluator import Ledger  # noqa: E402
from tests.optim.agents_guard import no_live_llm  # noqa: E402, F401
from tests.optim.b_s2_helpers import ObedientModel  # noqa: E402
from tests.optim.fake_hysys import no_real_hysys  # noqa: E402, F401

chooser_hook = t_rs.chooser_hook
observer_hook = t_rs.observer_hook

pytestmark = pytest.mark.usefixtures("no_live_llm")


def real_agents(model: ObedientModel) -> rs.AgentHooks:
    """A-S1's default seam with B-S2's real modules, the fake model in the context."""
    return dataclasses.replace(
        rs.default_agent_hooks(),
        context=lambda log_dir, live: h.AgentContext(log_dir=log_dir, live=live, call=model),
    )


def test_the_real_agents_drive_a_stand_in_run_on_the_skeleton_path(tmp_path, chooser_hook, observer_hook):
    case = t_rs.Case(tmp_path, budget=12)
    model = ObedientModel()
    code = case.run(
        arm="engine",
        agents=True,
        variables=case.variables,  # the skeleton path (a bench test)
        agent_hooks=real_agents(model),
        a4_hooks=t_rs.StubA4().hooks(),
        verify_front=True,
    )
    assert code == 0, case.output
    (run,) = [p for p in case.runs.iterdir() if (p / "agents").is_dir()]
    agents = run / "agents"

    # A1: once, from the model; its input holds no bound; the skeleton's held variables stay held
    (a1_record,) = [r for r in h.read_records(agents) if r["agent"] == "A1"]
    assert a1_record["source"] == "llm" and a1_record["accepted_try"] == 1
    a1_input = json.loads((agents / a1.INPUT_FILE).read_text(encoding="utf-8"))
    for key in a1.DROPPED_FROM_SKELETON:
        assert not a1._has_key(a1_input, key)
    skeleton = json.loads(case.variables.read_text(encoding="utf-8"))
    held = {v["id"] for v in skeleton["variables"] if v.get("opposed_by") == []}
    written = json.loads((run / "variables.json").read_text(encoding="utf-8"))
    assert {v["id"] for v in written["variables"] if not v["opposed_by"]} >= held
    assert all(v["provenance"].startswith(("derived:a1 ", "default:")) for v in written["variables"])
    assert not any(v["provenance"] == a1.FALLBACK_PROVENANCE for v in written["variables"])

    # A2: E4's fields from the model, linked to its record
    record = json.loads((case.search_dir() / "search.json").read_text(encoding="utf-8"))
    assert record["e4"]["source"] == "llm" and record["e4"]["rules"]["kept"].startswith("A2:")
    (a2_record,) = [r for r in h.read_records(agents) if r["agent"] == "A2"]
    assert a2_record["source"] == "llm" and record["e4"]["rules"]["a2_call_id"] == a2_record["call_id"]

    # A3: the launcher calls the real A3 after F1. On this stand-in F1 verifies no point (its
    # status is insufficient_calibration), so A3 refuses before any model call and the
    # launcher records it as not run. A3's answer on a verified front: test_agents_a3.py.
    front = json.loads((case.search_dir() / a3.FRONT_FILE).read_text(encoding="utf-8"))
    if any(p.get("verified") is True for p in front["points"]):
        a3_out = json.loads((case.search_dir() / a3.OUTPUT_JSON).read_text(encoding="utf-8"))
        assert a3_out["source"] == "llm"
        rows = Ledger(case.search_dir()).rows
        assert a3.recheck(case.search_dir(), rows, front["base_case_id"]) == []
        expected = {"A1": 1, "A2": 1, "A3": 1}
    else:
        outcome = case.summary()["agents"]["outcomes"]["A3"]
        assert "the front holds no verified point" in outcome["not_run"]
        assert not (case.search_dir() / a3.OUTPUT_JSON).exists()
        expected = {"A1": 1, "A2": 1}

    # one call each, every try logged, counted by summarize as the launcher writes it
    summary = h.summarize(agents)["agents"]
    assert {a: summary[a]["calls"] for a in expected} == expected
    assert all(summary[a]["fallbacks"][r] == 0 for a in expected for r in h.FALLBACK_REASONS)
    assert [c["system_prompt"].split(" of a ")[0] for c in model.calls] == [
        f"You are agent {a}" for a in expected]
    assert all(c["images_b64"] == () for c in model.calls)
    launcher = case.summary()["agents"]["outcomes"]
    assert launcher["A1"]["source"] == "llm" and launcher["A2"]["source"] == "llm"
