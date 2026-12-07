"""Stand-in tests of part ``column_final``'s distillate retake (amendment 214, part A;
Haochen's word "Both A and B", relayed by the advising session on 7 December 2026).

T1, the golden tests, pin the calls of the column step of today, at ``06d67ad``, for a
long-order chain whose ``column_final`` passes on its first call and for a short-order
chain: each call of ``column_step.run`` that the stage makes, with its part, half, reset
and parameters (as G9 of ``test_fix_col_reflux_raise.py`` records its keywords). The
part, half and reset of each call stand here as literals, and so do the parameters'
keys. The chains run on the stage tests' answer sheet, a development case, so the
parameters' numbers are not written here: the whole list of parameters is pinned by the
SHA-256 of its canonical JSON, taken at ``06d67ad``, and the short order's
``start_pair.json`` the same way. No HYSYS, no model call."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from sketch2sim.optim.spec_loop import __main__ as command
from sketch2sim.optim.spec_loop import column_step

from . import test_spec_loop_stage as stage_tests
from .standin_fork_build import no_real_hysys  # noqa: F401 - the autouse guard
from .test_spec_loop_long_order import _run as long_run
from .test_spec_loop_long_order import long_chain, stage_chain  # noqa: F401
from .test_spec_loop_stage import chain  # noqa: F401 - the fixture

LONG_CALLS = [
    ("column_start", "start", True),
    ("column_final", "final", False),
    ("reaction_closed", "start", False),
    ("reaction_closed", "final", False),
]
"""The long-order chain's calls of the column step at ``06d67ad``: part, half, reset."""
SHORT_CALLS = [("column", "both", True)]
"""The short-order chain's one call at ``06d67ad``: part, half, reset."""
PARAM_KEYS = [
    "condenser_temperature_C",
    "final_pair",
    "iteration_cap",
    "start_goals",
    "start_pair",
]
"""The keys of each call's parameters at ``06d67ad``, sorted."""
GOLD_LONG = "dcbff8f146c9aadf902f8eed600033b0177601106d61c8bf6e7be49460e36d78"
"""The SHA-256 of the long-order chain's calls, parameters included (:func:`_sha`)."""
GOLD_SHORT = "f6d069ab2fcff26d4d62e7e90b1314919ab37067facad8d755017c0363e166f7"
"""The SHA-256 of the short-order chain's calls, parameters included."""
GOLD_START_PAIR = "6916369c1a47073658e164b5d62b1074f6efeb66d757b114b5149277bfbf538e"
"""The SHA-256 of the short-order chain's ``start_pair.json``, as written."""
RETAKE_EVENTS = ("column_retake", "column_retake_skipped")
"""The events of the retake (amendment 214, A2 and A6)."""


def _recorded(monkeypatch) -> list[dict[str, Any]]:
    """Each call of ``column_step.run`` that the stage makes, in its order: its part,
    half, reset and parameters."""
    seen: list[dict[str, Any]] = []
    real = column_step.run

    def recording(*args, **kwargs):
        params = args[4] if len(args) > 4 else kwargs["params"]
        seen.append(
            {
                "part": kwargs.get("part"),
                "half": kwargs.get("half"),
                "reset": kwargs.get("reset"),
                "params": json.loads(json.dumps(dict(params), default=str)),
            }
        )
        return real(*args, **kwargs)

    monkeypatch.setattr(column_step, "run", recording)
    return seen


def _sha(data: Any) -> str:
    """The SHA-256 of ``data`` as canonical JSON."""
    text = json.dumps(data, sort_keys=True)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _out(folder: Path) -> Path:
    return next((folder / "loop").glob("*/loop_result.json")).parent


def _events(log: list[dict[str, Any]], names: tuple[str, ...]) -> list[dict]:
    return [e for e in log if e.get("event") in names]


def test_t1_golden_the_long_orders_column_calls_are_those_of_06d67ad(
    long_chain,  # noqa: F811 - the long order tests' fixture
    monkeypatch,
):
    """T1 (amendment 214, part A): a long-order chain whose ``column_final`` passes on
    its first call makes the calls of the column step of ``06d67ad``, compared whole:
    the rule's start half in ``column_start``; the rule's final half in
    ``column_final`` on the same parameters; the cure's switch (the start half without
    a reset) and its ramp (the final half on the switch's parameters) in
    ``reaction_closed``. No retake, no file of it and no event of it."""
    calls = _recorded(monkeypatch)
    code, out = long_run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code == command.EXIT["ok"], log[-8:]
    assert [(c["part"], c["half"], c["reset"]) for c in calls] == LONG_CALLS
    assert all(sorted(c["params"]) == PARAM_KEYS for c in calls)
    start, final, switch, ramp = (c["params"] for c in calls)
    assert final == start and ramp == switch
    assert _sha(calls) == GOLD_LONG, _sha(calls)
    assert not (out / "start_pair_retake.json").exists()
    assert _events(log, RETAKE_EVENTS) == []


def test_t1_golden_the_short_orders_column_call_is_that_of_06d67ad(
    chain,  # noqa: F811 - the stage tests' fixture
    monkeypatch,
):
    """T1 (amendment 214, part A): in the short order the rule's one call of the column
    step (both halves, with the reset) is the one of ``06d67ad``, compared whole; its
    ``start_pair.json`` is the same file; one ``column_feed`` event; no retake, no file
    of it and no event of it."""
    calls = _recorded(monkeypatch)
    code = command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)
    log = stage_tests._log(chain.folder)
    assert code == command.EXIT["ok"], log[-8:]
    out = _out(chain.folder)
    assert [(c["part"], c["half"], c["reset"]) for c in calls] == SHORT_CALLS
    assert sorted(calls[0]["params"]) == PARAM_KEYS
    assert _sha(calls) == GOLD_SHORT, _sha(calls)
    written = (out / "start_pair.json").read_bytes()
    assert hashlib.sha256(written).hexdigest() == GOLD_START_PAIR
    assert len(_events(log, ("column_feed",))) == 1
    assert not (out / "start_pair_retake.json").exists()
    assert _events(log, RETAKE_EVENTS) == []
