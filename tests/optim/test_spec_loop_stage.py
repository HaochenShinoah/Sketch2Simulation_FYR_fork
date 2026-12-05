"""Stand-in tests of the command's stage ``loop`` (``spec_loop.stage``; stream B-S1).

``--stage fork`` and ``--stage d0`` run on the crop-shaped stand-in (``b_s1_helpers``);
the loop stage then runs on :class:`fake_spec_flowsheet.FakeSpecFlowsheet`, seeded from
D0's record (the crop's units by D0's names, the column wired to its feed and products),
with a fake harness for the reader and A1 (A1 gives the tee's split, which the sheet does
not answer), the ``case_basis`` stub and the stand-in's own component reads. The stage
ends at ``built.hsc``, ``export/`` and ``loop_result.json`` (``STRUCTURE.md`` 4.6).
Every number but the sheet's answers is made up. No HYSYS, no model call.
"""

from __future__ import annotations

import hashlib
import json
import math
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from sketch2sim.optim.gate import GateInputs
from sketch2sim.optim.settings import loader
from sketch2sim.optim.spec_loop import __main__ as command
from sketch2sim.optim.spec_loop import column_step
from sketch2sim.optim.spec_loop import stage as stg
from sketch2sim.optim.spec_loop.case import CaseObjects
from sketch2sim.optim.spec_loop.status import CasePlan

from . import b_s1_helpers as helpers
from .fake_spec_flowsheet import BOILING_POINTS_C, MOLECULAR_WEIGHTS, FakeSpecFlowsheet
from .standin_fork_build import no_real_hysys  # noqa: F401 - the autouse guard

ROOT = Path(__file__).resolve().parents[2]
ORACLE2 = ROOT / "docs" / "optimization" / "sprint" / "oracle2"
TEE = "TEE_FROM_V-102_OVERHEAD"
CROP_SPECS = (
    # name, type, goal, active, unit: the template's start-up set on (with its
    # overhead vapour rate, as the partial-condenser template has it: review 3,
    # blocker 1), D0's two and the condenser temperature off, no goal written yet
    ("Reflux Ratio", "clmrefluxspec", None, True, ""),
    ("Distillate Rate", "clmdrawspec", None, True, "kgmole/h"),
    ("Ovhd Vap Rate", "clmdrawspec", None, True, "kgmole/h"),
    ("Reflux Rate", "clmrefluxratespec", None, False, "kgmole/h"),
    ("Btms Prod Rate", "clmdrawspec", None, False, "kgmole/h"),
    ("Benzene Purity", "clmcompfracspec", None, False, ""),
    ("Benzene Recovery", "clmcomprecoveryspec", None, False, ""),
    ("Condenser Temperature", "clmtempspec", None, False, "C"),
)
WIRING = {
    "feed": "Column Feed",
    "distillate": "Top Product",
    "bottoms": "Column Bottoms",
    "vapour": "Drum Gas",
}


@dataclass
class Outcome:
    agent: str
    call_id: str
    value: Any
    source: str
    fallback_reason: str | None
    tries: int


STOP = {
    "action": "stop",
    "reason": "the stand-in's builder stops",
    "expect": "nothing",
    "proposals": [],
    "step": None,
    "params": [],
    "checkpoint": None,
    "object": None,
    "value": None,
}


class Harness:
    """B-S2's ``run_agent`` of the stand-in: the reader reads nothing; A1 gives the
    fallback's values with the tee's split as its own (source ``llm``, with a reason); a
    free round's builder gives the scripted answers in turn (then ``stop``)."""

    def __init__(self, split=(0.9, 0.1), free=()):
        self.split = None if split is None else list(split)
        self.calls, self.free = [], list(free)

    def __call__(
        self,
        *,
        agent,
        ctx,
        system_prompt,
        user_prompt,
        schema,
        schema_name,
        validate,
        fallback,
        images_b64=(),
        budget_s=None,
    ):
        self.calls.append(
            {
                "agent": agent,
                "images": len(images_b64),
                "schema": schema_name,
                "prompt": user_prompt,
                "budget_s": budget_s,
            }
        )
        if schema_name == "free_round_action":
            call_id = f"builder-{len(self.calls)}"
            answer = self.free.pop(0) if self.free else STOP
            if callable(answer):  # made from what the call is shown
                answer = answer(user_prompt)
            value, problems = validate(answer)
            if problems:
                return Outcome(agent, call_id, None, "fallback", "rejected", 1)
            return Outcome(agent, call_id, value, "llm", None, 1)
        if agent == "reader":
            value, problems = validate({"values": []})
            assert not problems
            return Outcome(agent, "reader-1", value, "llm", None, 1)
        items = [
            {
                "slot_id": p.slot,
                "value": p.value,
                "unit": p.unit,
                "source": p.source,
                "ref": p.ref,
                "reason": "from the answer sheet or defaults.csv",
            }
            for p in fallback("scripted")
        ]
        if self.split is not None:  # else A1 leaves the tee's split open
            items.append(
                {
                    "slot_id": f"{TEE}:splits",
                    "value": self.split,
                    "unit": "",
                    "source": "llm",
                    "ref": "A1-2",
                    "reason": "a made-up split of the stand-in",
                }
            )
        value, problems = validate({"proposals": items})
        if problems and self.split is None:  # A1's tries refused: the fallback's values
            return Outcome(
                agent, "A1-2", fallback("rejected_3"), "fallback", "rejected_3", 3
            )
        assert not problems, problems
        return Outcome(agent, "A1-2", value, "llm", None, 1)


def seed_from(record: dict[str, Any]):
    """Build D0's operations in the stand-in (the column is the stand-in's own)."""

    def seed(fake: FakeSpecFlowsheet) -> None:
        for name, op in record["structure_operations"].items():
            for streams in op["ports"].values():
                for stream in streams:
                    fake.streams.setdefault(stream, {})
            if op["type"] == "distillation":
                continue
            puts: dict[str, Any] = {}
            ports: dict[str, list[str]] = {}
            for port, streams in op["ports"].items():
                if port in ("Feeds", "Products"):
                    ports[port] = list(streams)
                elif streams:
                    puts[port] = streams[0]
            for energy in op.get("energy") or []:
                fake.energy.setdefault(energy, {})
                puts["EnergyStream"] = energy
            fake.units[name] = {"type": op["type"], "puts": puts, "ports": ports}

    return seed


@pytest.fixture
def chain(tmp_path):
    protected_dir = tmp_path / "protected"
    protected_dir.mkdir()
    protected = {}
    for name in command.PROTECTED:
        data = f"made-up {name}".encode()
        (protected_dir / name).write_bytes(data)
        protected[name] = hashlib.sha256(data).hexdigest()
    world, factory = helpers.crop_world()
    hooks = command.Hooks(
        fork_build=helpers.write_crop_build,
        session_factory=factory,
        process_table=world.table,
        protected_dir=protected_dir,
        protected=protected,
        timeouts={k: 60.0 for k in command.D0_TIMEOUTS},
    )
    folder = tmp_path / "runs" / "new_oracle2" / "r1"
    marker = tmp_path / "logs" / "notes_B" / "HYSYS_IN_USE_B-S1.md"
    argv = [
        "--case",
        "oracle2",
        "--image",
        str(ORACLE2 / "cs4_separation.png"),
        "--answers",
        str(ORACLE2 / "answers.json"),
        "--settings",
        str(loader.TEMPLATE_PATH),
        "--run-folder",
        str(folder),
        "--marker",
        str(marker),
        "--deadline-min",
        # round 0 holds five writes under the release deadline of 240 s (the row
        # RELEASE-S: amendment 127, 127.3, item 5 (b)), 1620 s with its save: more
        # than the 1500 s that 40 minutes leave after the end reserve
        "60",
        "--fake",
    ]
    for stage in ("fork", "d0"):
        assert command.main([*argv, "--stage", stage], hooks=hooks) == 0
    record = json.loads(
        next((folder / "d0").glob("*/d0_record.json")).read_text(encoding="utf-8")
    )
    fake = FakeSpecFlowsheet(
        components=record["component_order"],
        column=record["columns"]["T-101"]["hysys_name"],
        specs=CROP_SPECS,
        column_streams=WIRING,
        seed=seed_from(record),
    )
    hooks.loop = {
        "session_factory": lambda log: fake.session(log=log),
        "run_agent": Harness(),
        # the free rounds' try length, given as the command's agent_seam gives the pin's
        # (R39): 0.0, what the stage took on this branch before R39; the tests of R39
        # (test_spec_loop_r35_r39.py) take it out or give their own
        "builder_try_s": 0.0,
        "case_basis": helpers.STUB_CASE_BASIS,
        "properties": lambda session, components: {
            c: {
                "tb_C": BOILING_POINTS_C[c],
                "mw": MOLECULAR_WEIGHTS[c],
                "source": "the stand-in's fixture",
            }
            for c in components
        },
    }
    return SimpleNamespace(
        hooks=hooks,
        argv=argv,
        folder=folder,
        marker=marker,
        fake=fake,
        record=record,
    )


def _log(folder: Path) -> list[dict]:
    return [
        json.loads(x)
        for x in (folder / "spec_loop_log.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ]


def _passes(chain) -> list[dict]:
    """The pass tests' verdicts (event ``pass_test``): rounds.jsonl holds only the fields
    that STRUCTURE.md 4.6 names (review T9-r, finding 5)."""
    return [e for e in _log(chain.folder) if e["event"] == "pass_test"]


def _loop_end(chain) -> dict:
    """The last part and the checkpoints (event ``loop_end``; not in loop_result.json)."""
    return [e for e in _log(chain.folder) if e["event"] == "loop_end"][-1]


def _jsonl(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]


def test_the_loop_stage_builds_the_crop_and_ends_at_built_hsc_and_the_export(chain):
    code = command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)
    assert code == command.EXIT["ok"], _log(chain.folder)[-6:]
    out = next((chain.folder / "loop").glob("*/loop_result.json")).parent
    result = json.loads((out / "loop_result.json").read_text(encoding="utf-8"))
    assert result["solved"] and result["active_pair"] == ["purity", "reflux_ratio"]
    assert "accepted" not in result
    # the agents on: the free rounds were ready, and no part needed one
    assert result["free_rounds"] == "on" and result["book"] == "closed"
    assert result["rounds"] == 0 and _loop_end(chain)["last_part"] == "open_loop"
    checkpoints = _loop_end(chain)["checkpoints"]
    assert set(checkpoints) == {"d0", "round0", "column", "open_loop"}
    assert all(Path(p).is_file() for p in checkpoints.values())
    # loop_result.json: the fields of STRUCTURE.md 4.6 and no other (finding 5)
    assert set(result) == {
        "solved",
        "rounds",
        "stop_reason",
        "unsolved",
        "active_pair",
        "calls_used",
        "call_ids",
        "seconds",
        "free_rounds",
        "book",
        "inputs",
        "answers_unused",  # amendment 26, 26.4, item 7
        "call_limit",  # amendment 29, 29.3, capped by 31.5 (55 since 137.3, item 3)
        "beds_off_band",  # amendment 85, 85.3, (r4); its source: 89.3, item 2
    }
    assert result["beds_off_band"] == {}  # the short order: no reaction part
    # the reader's call and the builder's (review 4, item 7)
    assert result["call_ids"] == ["reader-1", "A1-2"] and result["calls_used"] == 2
    assert result["seconds"] >= 0
    d0_record = next((chain.folder / "d0").glob("*/d0_record.json"))
    run_id = chain.record.get("run_id") or d0_record.parent.name
    driver = chain.folder / f"d0_driver_{run_id}.json"
    assert result["inputs"]["d0"] == {
        "run_id": run_id,
        "sha256": hashlib.sha256(d0_record.read_bytes()).hexdigest(),
        "driver_sha256": hashlib.sha256(driver.read_bytes()).hexdigest(),
    }
    assert (
        result["inputs"]["answers_sha256"]
        == hashlib.sha256((ORACLE2 / "answers.json").read_bytes()).hexdigest()
    )
    rounds = _jsonl(out / "rounds.jsonl")
    assert [(r["part"], r["action"], r["by"]) for r in rounds] == [
        ("round0", "fixed", "code"),
        ("round0", "passed", "code"),
        ("column", "fixed", "code"),
        ("column", "passed", "code"),
        ("open_loop", "fixed", "code"),
        ("open_loop", "passed", "code"),
        ("done", "fixed", "code"),
    ]
    assert [r["checkpoint"] for r in rounds if r["action"] == "passed"] == [
        "round0",
        "column",
        "open_loop",
    ]
    # the column part's fixed action: the column step on the rule's parameters (4.6)
    (step,) = [json.loads(p.read_text("utf-8")) for p in (out / "steps").iterdir()]
    assert step["step"] == "column" and step["by"] == "rule" and step["ok"]
    # the ramp starts from the product stream's fraction and makes its four steps
    # (amendment 85, 85.3, (r2)): six runs with the start pair's and the switch's
    ramp = step["result"]["ramp"]
    assert (ramp["from_source"], ramp["steps"], ramp["done"]) == ("stream", 4, 4)
    assert step["result"]["final_pair_active"] and step["result"]["runs"] == 6
    assert step["result"]["active_pair"] == ["purity", "reflux_ratio"]
    assert step["params"]["start_pair"] == ["reflux_ratio", "distillate_rate"]
    start = json.loads((out / "start_pair.json").read_text(encoding="utf-8"))
    assert start["keys"] == ["Benzene", "Toluene"] and start["feed"] == "Column Feed"
    assert start["distillate_kgmole_h"] == pytest.approx(
        start["flow_kgmole_h"] * start["z_light"] / start["x_distillate"]
    )
    built = out / "built.hsc"
    assert built.is_file()
    logged = [e for e in _log(chain.folder) if e["event"] == "built"]
    assert logged[-1]["sha256"] == hashlib.sha256(built.read_bytes()).hexdigest()
    saves = [e for e in _log(chain.folder) if e["event"] == "save_as"]
    assert saves and Path(saves[-1]["path"]) == built.resolve()
    export = out / "export"
    files = {f.name for f in export.iterdir()}
    assert files == {
        "gate_inputs.json",
        "lookup.json",
        "physical.json",
        "spec_manifest.json",
        "base_reads.json",
    }
    gate_inputs = GateInputs.model_validate(
        json.loads((export / "gate_inputs.json").read_text(encoding="utf-8"))
    )
    assert gate_inputs.recycles == () and gate_inputs.pin.value == pytest.approx(0.996)
    assert gate_inputs.product.stream == "Product"
    lookup = json.loads((export / "lookup.json").read_text(encoding="utf-8"))
    assert lookup["names"]["recycle"] == []
    physical = json.loads((export / "physical.json").read_text(encoding="utf-8"))
    assert physical["beds"] == []
    manifest = json.loads((export / "spec_manifest.json").read_text(encoding="utf-8"))
    column = manifest["units"]["T-101"]
    assert set(column["energy_streams"]) == {"condenser", "reboiler"}
    base_reads = json.loads((export / "base_reads.json").read_text(encoding="utf-8"))
    column_name = chain.record["columns"]["T-101"]["hysys_name"]
    assert base_reads[
        f"column_spec|{column_name}/Benzene Purity|GoalValue|-"
    ] == pytest.approx(0.996)
    assert base_reads["operation|Tee from V-102 (overhead)|SplitsValue[0]|-"] == 0.9
    # the stage count in B-S2's key (review 4, item 6)
    assert (
        base_reads[f"tray_section|{column_name}/Main Tower|NumberOfTrays|stages"] == 23
    )
    # built.hsc is saved before the export is read (review 4, item 4)
    names = [e["event"] for e in _log(chain.folder)]
    assert names.index("save_as") < names.index("export_parts") < names.index("built")
    assert all(key.count("|") == 3 for key in base_reads)
    # acceptance, the base folder and the dry run are later stages of the chain
    assert not list(chain.folder.rglob("accept.json"))
    assert not list(chain.folder.rglob("base_snapshot.json"))
    assert not (chain.folder / "base").exists()
    assert not chain.marker.exists()
    written = _jsonl(out / "proposals.jsonl")
    sources = {w["source"] for w in written}
    assert {"answer", "DEFAULT", "rule", "llm", "repair"} <= sources
    split = [w for w in written if w["object_name"] == "Tee from V-102 (overhead)"]
    assert split and split[0]["source"] == "llm"
    agents = [c["agent"] for c in chain.hooks.loop["run_agent"].calls]
    assert agents == ["reader", "builder"]
    assert [c["images"] for c in chain.hooks.loop["run_agent"].calls] == [1, 0]


def test_the_pre_round_solves_the_column_feed_before_the_start_pair(chain):
    command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)
    events = [e["event"] for e in _log(chain.folder)]
    first_release = events.index("release", events.index("work_copy"))
    assert events.index("column_feed") > first_release
    assert events.index("column_feed") < events.index("column_reset")
    assert events.index("column_reset") < events.index("column_step")


def test_without_a_property_read_the_stage_stops_and_asks(chain):
    del chain.hooks.loop["properties"]
    code = command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)
    assert code == command.EXIT["named_stop"]
    stop = json.loads((chain.folder / "questions.json").read_text(encoding="utf-8"))
    assert stop["stage"] == "loop" and stop["stop"] == "properties_unverified"
    assert not list((chain.folder / "loop").glob("*/work.hsc"))  # nothing opened


def test_with_the_agents_off_the_tee_stays_open_and_the_loop_ends_unsolved(chain):
    del chain.hooks.loop["run_agent"]
    code = command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)
    assert code == command.EXIT["unsolved"]
    out = next((chain.folder / "loop").glob("*/loop_result.json")).parent
    result = json.loads((out / "loop_result.json").read_text(encoding="utf-8"))
    assert not result["solved"] and result["calls_used"] == 0
    assert not (out / "built.hsc").exists() and not (out / "export").exists()
    assert result["free_rounds"] == "off"  # STRUCTURE.md 6.5, case (a)
    # the column converged with the tee still open: the final pair was switched all the
    # same (P8's first HYSYS run; STRUCTURE.md section 8, "when it has solved"), and the
    # column part passed; the open loop did not
    assert result["active_pair"] == ["purity", "reflux_ratio"]
    rounds = _jsonl(out / "rounds.jsonl")
    assert ("column", "passed") in [(r["part"], r["action"]) for r in rounds]
    assert [r["action"] for r in rounds if r["part"] == "open_loop"] == [
        "fixed",
        "reset_and_run",
        "raise_cap_once",
        "stop",
    ]
    assert _loop_end(chain)["last_part"] == "open_loop"
    assert result["stop_reason"] == "the fixed menu ended on part open_loop"
    assert "Tee from V-102 (overhead)" in result["unsolved"]["unsolved_units"]
    fill = [e for e in _log(chain.folder) if e["event"] == "fill"][0]
    assert [q["slot"] for q in fill["questions"]] == [f"{TEE}:splits"]
    # the fixed menu (6.5): the working case replaced by the last checkpoint, then the
    # column's cap raised through the door to COLUMN-CAP-MAX
    resets = [e for e in _log(chain.folder) if e["event"] == "reset"]
    assert [e["checkpoint"] for e in resets] == ["column"]
    lines = _jsonl(out / "write_log.jsonl")
    caps = [x for x in lines if x["member"] == "MaximumIterations"]
    assert [x["value"] for x in caps][-1] == 10000 and caps[-1]["ok"]


def test_the_fork_builds_dropped_writes_are_logged_and_switched_off():
    dropped, kept = stg.fork_build_writes(
        [
            {
                "member": "GoalValue",
                "line": 40,
                "code": 'cf.Specifications.Item("Reflux Ratio").GoalValue = 2.0',
            },
            {
                "member": "SetValue",
                "line": 41,
                "code": 'flowsheet.EnergyStreams.Item("Q-1").HeatFlow.SetValue(100.0, "kW")',
            },
            {
                "member": "SetValue",
                "line": 42,
                "code": 'flowsheet.MaterialStreams.Item("S9").Temperature.SetValue(40.0, "C")',
            },
        ]
    )
    assert [(d["class"], d["spec"]) for d in dropped] == [
        ("reflux", "Reflux Ratio"),
        ("duty", None),
    ]
    assert [k["class"] for k in kept] == ["temperature"]
    assert all("2.0" not in str(d) and "100.0" not in str(d) for d in dropped)


# -- the column's preparation, on a recording stand-in ------------------------------------


class _Spec:
    def __init__(self, name, active=False):
        self.name, self.IsActive, self.SpecifiedStage = name, active, None


class _StuckSpec(_Spec):
    """A specification whose switch HYSYS does not take: it stays on."""

    @property
    def IsActive(self):  # noqa: N802
        return True

    @IsActive.setter
    def IsActive(self, value):  # noqa: N802
        pass


class _Names:
    def __init__(self, column, active_only):
        self.column, self.active_only = column, active_only

    @property
    def Names(self):  # noqa: N802
        return tuple(
            n
            for n, s in self.column.specs.items()
            if s.IsActive or not self.active_only
        )

    def Add(self, name, kind):  # noqa: N802
        return self.column._add(name, kind)


class _Column:
    """A column flowsheet that records what is made and written."""

    def __init__(self, names, stuck=()):
        self.specs = {
            n: (_StuckSpec(n) if n in stuck else _Spec(n, active=True)) for n in names
        }
        self.added, self.MaximumIterations, self.resets = [], None, 0
        stage = SimpleNamespace(name="Condenser")
        self.condenser = SimpleNamespace(SeparationStage=stage, CondenserType=0)
        self.Operations = SimpleNamespace(
            Item=lambda n: self.condenser if n == "Condenser" else None
        )
        self.Specifications = _Names(self, active_only=False)
        self.ActiveSpecifications = _Names(self, active_only=True)

    def _add(self, name, kind):
        self.added.append((name, kind))
        self.specs[name] = _Spec(name)
        return self.specs[name]

    def Reset(self):  # noqa: N802
        self.resets += 1


class _Session:
    def __init__(self):
        self.case = SimpleNamespace(Solver=SimpleNamespace(IsSolving=False))
        self.holds = 0

    def hold(self):
        self.holds += 1

    def release(self):
        pass

    @contextmanager
    def deadline(self, seconds):
        yield


def _prepared(partial, names, stuck=(), start=False, **kwargs):
    column = _Column(names, stuck)

    def lookup(word, name):
        if word == "column_flowsheet":
            return column
        if word == "condenser":
            return column.condenser
        if word == "column_specification":
            spec = name.rsplit("/", 1)[1]
            if spec not in column.specs:
                raise LookupError(spec)
            return column.specs[spec]
        raise LookupError(word)

    case = CaseObjects(
        CasePlan(()),
        [],
        {},
        column="T-1 Column",
        column_label="T-1",
        spec_names={
            "reflux_ratio": "Reflux Ratio",
            "distillate_rate": "Distillate Rate",
            "purity": "A Purity",
            "recovery": "A Recovery",
            **({"condenser_temperature": "Condenser Temperature"} if partial else {}),
        },
        partial=partial,
    )
    import tempfile

    from sketch2sim.optim.hysys.com_facts import load_registry
    from sketch2sim.optim.spec_loop.templates import load_defaults
    from sketch2sim.optim.spec_loop.writer import Door

    events = []
    session = _Session()
    log = lambda e, r: events.append((e, r))  # noqa: E731
    door = Door(
        session,
        lookup,
        Path(tempfile.mkdtemp()),
        registry=load_registry(),
        defaults=load_defaults(),
        log=log,
        release_deadline_s=60.0,
    )
    _, every = stg.prepare_column(
        session,
        lookup,
        case,
        cap=1000,
        release_s=60.0,
        log=log,
        door=door,
        **kwargs,
    )
    column.off_after_prepare = {n for n, s in column.specs.items() if s.IsActive}
    if start:
        stg.start_column(
            session, lookup, case, starts=[], every=every, door=door, log=log
        )
    column.door_dir = door.out_dir
    return column, events


def test_a_partial_condenser_gets_its_temperature_spec_made_and_the_start_pair_on():
    column, events = _prepared(
        True,
        ["Reflux Ratio", "Distillate Rate", "A Purity", "A Recovery", "Ovhd Vap Rate"],
        switch_off=["Ovhd Vap Rate"],
        start=True,
    )
    assert column.off_after_prepare == set()  # review 3, should-fix 8 (c)
    assert column.added == [("Condenser Temperature", "clmtempspec")]
    assert column.specs["Condenser Temperature"].SpecifiedStage.name == "Condenser"
    active = {n: s.IsActive for n, s in column.specs.items()}
    assert active == {
        "Reflux Ratio": True,
        "Distillate Rate": True,
        "A Purity": False,
        "A Recovery": False,
        "Ovhd Vap Rate": False,
        "Condenser Temperature": True,
    }
    assert column.MaximumIterations == 1000 and column.condenser.CondenserType == 0
    assert (
        column.resets == 1
        and (
            "column_reset",
            {"column": "T-1 Column", "reason": "after the pre-round"},
        )
        in events
    )
    lines = [
        json.loads(x)
        for x in (column.door_dir / "write_log.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ]
    reset = [x for x in lines if x["member"] == "Reset"]
    assert reset and reset[0]["block"] == "reset after the pre-round" and reset[0]["ok"]
    # amendment 12, 12.2, item 1: the bind (seq 3 of the P4 run, a put inside a block)
    # carries its read-back; the specification's Add writes no value and reads null
    (bind,) = [x for x in lines if x["member"] == "SpecifiedStage"]
    assert bind["value"] == "Condenser" and bind["read_back"] == "Condenser"
    assert bind["read_back_ok"] is True
    (add,) = [x for x in lines if x["member"] == "Specifications.Add"]
    assert add["read_back"] is None and add["read_back_ok"] is None
    assert [x["seq"] for x in lines] == sorted(x["seq"] for x in lines)


def test_a_total_condenser_gets_its_type_written_with_the_solver_free():
    column, events = _prepared(
        False,
        ["Reflux Ratio", "Distillate Rate", "A Purity", "A Recovery"],
        switch_off=[],
    )
    assert column.condenser.CondenserType == stg.CONDENSER_TOTAL
    assert column.added == [] and column.resets == 0
    assert [e for e, _ in events].index("condenser_type") < [
        e for e, _ in events
    ].index("hold")


def test_every_specification_of_the_column_is_switched_and_read_back():
    """Review 3, blocker 1: the template's other specifications, on at the start, end
    off; the active list read back equals the wanted set."""
    names = [
        "Reflux Ratio",
        "Distillate Rate",
        "Ovhd Vap Rate",
        "Reflux Rate",
        "Btms Prod Rate",
        "A Purity",
        "A Recovery",
        "Condenser Temperature",
    ]
    column, events = _prepared(True, names, switch_off=[], start=True)
    assert column.off_after_prepare == set()
    assert {n for n, s in column.specs.items() if s.IsActive} == {
        "Reflux Ratio",
        "Distillate Rate",
        "Condenser Temperature",
    }
    read = [r for e, r in events if e == "active_specs"]
    assert read and read[-1]["read"] == read[-1]["wanted"]


def test_a_switch_that_hysys_does_not_take_is_a_named_stop():
    names = [
        "Reflux Ratio",
        "Distillate Rate",
        "Ovhd Vap Rate",
        "A Purity",
        "A Recovery",
    ]
    with pytest.raises(stg.LoopStop) as stop:
        _prepared(False, names, stuck=("Ovhd Vap Rate",), switch_off=[])
    # the door's read-back catches it first: a failed write of the switch
    assert stop.value.code == "spec_off_switch"
    assert "Ovhd Vap Rate" in str(stop.value) and "read back differs" in str(stop.value)


def test_the_stage_writes_only_through_the_door(chain):
    """Task 4: one write-log line per write attempt, numbered in order; each proposal
    that passed its checks names its line; every read-back that was made agrees."""
    assert command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks) == 0
    out = next((chain.folder / "loop").glob("*/loop_result.json")).parent
    lines = _jsonl(out / "write_log.jsonl")
    proposals = _jsonl(out / "proposals.jsonl")
    assert [x["seq"] for x in lines] == list(range(1, len(lines) + 1))
    assert all(x["ok"] for x in lines)
    assert all(x["read_back_ok"] in (True, None) for x in lines)
    assert any(x["read_back_ok"] is True for x in lines)
    written = sorted(
        p["written_seq"] for p in proposals if p["written_seq"] is not None
    )
    block_seqs = {x["seq"] for x in lines if "block" in x}
    assert written == sorted(x["seq"] for x in lines if x["seq"] not in block_seqs)
    assert {x["part"] for x in lines} >= {"round0", "column"}
    assert {x["by"] for x in lines} >= {"builder", "rule"}
    holds = {x["hold"] for x in lines}
    assert 0 in holds and max(holds) >= 3  # free writes, then held passes


# -- the export parts (task 5 (b)) ------------------------------------------------------


def test_the_recycles_come_from_the_d0_record_with_their_two_streams():
    record = {
        "recycles": {
            "RCY-1": {
                "hysys_name": "RCY-1",
                "recycle_convergence": 2,
                "is_ignored": True,
            }
        },
        "structure_operations": {
            "RCY-1": {"type": "recycle", "feeds": ["S7"], "products": ["S7 est"]}
        },
    }
    assert stg.recycles_of(record) == [
        {"name": "RCY-1", "inlet": "S7", "outlet": "S7 est"}
    ]
    assert stg.recycles_of({"structure_operations": {}}) == []
    record["structure_operations"]["RCY-1"]["feeds"].append("S8")
    with pytest.raises(stg.LoopStop) as stop:
        stg.recycles_of(record)
    assert stop.value.code == "recycle_ports"


def _reaction_file(steps, n, beds, *, error=None):
    """``steps/<n>_reaction.json`` as ``FreeRounds`` writes it: R-S1's whole record under
    ``result`` (H4, question 2: no merge), its ``error`` on both."""
    own = {"step": "reaction", "result": {"beds": beds, "met": True}, "error": error}
    (steps / f"{n}_reaction.json").write_text(
        json.dumps(
            {"step": "reaction", "n": n, "result": own, "ok": True, "error": error}
        ),
        encoding="utf-8",
    )


def _bed(**values):
    """A bed with every key of R-S1's request 11 (``step_calls.BED_KEYS``)."""
    return {
        "name": "Bed A",
        "volume_m3": 1.0,
        "diameter_m": 0.05,
        "tubes": 400,
        "void_fraction": 1.0,
        "outlet_temperature_C": 300.0,
        "solved": True,
        "met": True,
        **values,
    }


def test_the_beds_come_from_the_last_reaction_step_with_the_d0_outlet(tmp_path):
    steps = tmp_path / "steps"
    steps.mkdir()
    for n, volume in ((1, 2.0), (2, 3.5), (10, 4.25)):
        _reaction_file(steps, n, [_bed(outlet="the step's outlet", volume_m3=volume)])
    # a refused call after it holds no result: passed over (step_calls.last_beds)
    _reaction_file(steps, 12, [], error={"class": "refused", "problems": ["x"]})
    (steps / "11_column.json").write_text("{}", encoding="utf-8")
    record = {"structure_operations": {"Bed A": {"feeds": ["In"], "products": ["Out"]}}}
    assert stg.beds_from_steps(tmp_path, record) == [
        {
            "hysys_name": "Bed A",
            "outlet": "Out",
            "area_m2": pytest.approx(math.pi * 0.05**2 / 4.0 * 400),
            "void_fraction": 1.0,
            "volume_m3": 4.25,  # step 10, not step 2: the numbers sort as numbers
        }
    ]
    assert stg.beds_from_steps(tmp_path / "no steps", record) == []


def test_a_bed_without_a_key_of_r_s1s_request_11_is_a_named_stop(tmp_path):
    steps = tmp_path / "steps"
    steps.mkdir()
    bed = _bed()
    del bed["outlet_temperature_C"]
    _reaction_file(steps, 3, [bed])
    with pytest.raises(stg.LoopStop) as stop:
        stg.beds_from_steps(tmp_path, {"structure_operations": {}})
    assert stop.value.code == "reaction_beds"
    assert "outlet_temperature_C" in str(stop.value)


@pytest.mark.parametrize(
    "volume", [None, 0.0, -1.0, float("nan"), float("inf"), True, "4"]
)
def test_a_bed_volume_that_is_not_a_finite_number_above_zero_is_left_out(
    tmp_path, volume
):
    """A-S2's request of 2 Dec, 15:03: ``volume_m3`` stands in ``physical.json`` only as a
    finite number above 0 (``plain_base``'s folder check refuses any other value of the
    key); a bed whose read-back gave no volume keeps its other keys and loses this one."""
    steps = tmp_path / "steps"
    steps.mkdir()
    _reaction_file(steps, 3, [_bed(volume_m3=volume)])
    record = {"structure_operations": {"Bed A": {"feeds": ["In"], "products": ["Out"]}}}
    (entry,) = stg.beds_from_steps(tmp_path, record)
    assert "volume_m3" not in entry
    assert entry["hysys_name"] == "Bed A" and entry["outlet"] == "Out"


class _Variable:
    def __init__(self, value):
        self.value = value

    def GetValue(self, unit):  # noqa: N802 - the COM name
        if isinstance(self.value, Exception):
            raise self.value
        return self.value


class _EmptySpec:
    @property
    def GoalValue(self):  # noqa: N802 - the COM name
        raise RuntimeError("E_FAIL")


def test_base_reads_take_each_written_slot_through_a_verified_read():
    from sketch2sim.optim.spec_loop.proposals import Proposal

    def proposal(kind, name, member, access="call"):
        return Proposal(kind, name, member, access, 1.0, "", "answer", "x")

    objects = {
        ("stream", "S1"): SimpleNamespace(
            Temperature=_Variable(40.0), Pressure=_Variable(-32767.0)
        ),
        ("operation", "TEE-1"): SimpleNamespace(SplitsValue=(0.25, 0.75)),
        ("operation", "E-1"): SimpleNamespace(PressureDrop=_Variable(5.0)),
        ("column_specification", "C-1/Spec A"): _EmptySpec(),
        ("tray_section", "C-1/Main Tower"): SimpleNamespace(
            TopStagePressure=_Variable(150.0)
        ),
    }
    unverified = {("heater", "PressureDrop.GetValue")}
    registry = SimpleNamespace(
        is_verified=lambda kind, member, access: (kind, member) not in unverified
    )
    reads, left = stg.base_reads_for(
        lambda word, name: objects[(word, name)],
        [
            proposal("material_stream", "S1", "Temperature.SetValue"),
            proposal("material_stream", "S1", "Temperature.SetValue"),  # once
            proposal("material_stream", "S1", "Pressure.SetValue"),
            proposal("tee", "TEE-1", "SplitsValue", "put"),
            proposal("heater", "E-1", "PressureDrop.SetValue"),
            proposal("column_specification", "C-1/Spec A", "GoalValue", "put"),
            proposal("column_specification", "C-1/Spec A", "IsActive", "put"),
            proposal("tray_section", "C-1/Main Tower", "TopStagePressure.SetValue"),
        ],
        registry,
    )
    assert reads == {
        "stream|S1|Temperature|C": 40.0,
        "operation|TEE-1|SplitsValue[0]|-": 0.25,
        "operation|TEE-1|SplitsValue[1]|-": 0.75,
        "tray_section|C-1/Main Tower|TopStagePressure|kPa": 150.0,
    }
    assert {x["key"]: x["why"] for x in left} == {
        "stream|S1|Pressure|kPa": "unknown",
        "operation|E-1|PressureDrop|kPa": "no verified read",
        "column_spec|C-1/Spec A|GoalValue|-": "RuntimeError: E_FAIL",
    }


# -- task 5 (i): review 3's should-fix items 6, 8 and 9 ------------------------------------


def test_a_dropped_stream_write_is_named_for_its_erase_and_others_are_not():
    erasable = stg.classify_fork_write(
        {
            "member": "SetValue",
            "line": 7,
            "code": 'fs.MaterialStreams.Item("S9").MolarFlow.SetValue(10.0, "kgmole/h")',
        }
    )
    assert erasable["target"] == {
        "word": "stream",
        "name": "S9",
        "variable": "MolarFlow",
    }
    assert "10.0" not in json.dumps(erasable)
    energy = stg.classify_fork_write(
        {
            "member": "Value",
            "line": 8,
            "code": 'fs.EnergyStreams.Item("Q-1").HeatFlow.Value = 5.0',
        }
    )
    assert energy["target"] == {
        "word": "energy_stream",
        "name": "Q-1",
        "variable": "HeatFlow",
    }
    other = stg.classify_fork_write(
        {"member": "DutyValue", "line": 9, "code": 'units["E-1"].DutyValue = 5.0'}
    )
    assert other["target"] is None and other["class"] == "duty"


class _Erasable:
    def __init__(self):
        self.erased = 0

    def Erase(self):  # noqa: N802 - the COM name
        self.erased += 1


def test_the_dropped_stream_writes_are_erased_through_the_door_under_one_hold(tmp_path):
    from sketch2sim.optim.hysys.com_facts import load_registry
    from sketch2sim.optim.spec_loop.templates import load_defaults
    from sketch2sim.optim.spec_loop.writer import Door

    flow, duty = _Erasable(), _Erasable()
    objects = {
        ("stream", "S9"): SimpleNamespace(MolarFlow=flow),
        ("energy_stream", "Q-1"): SimpleNamespace(HeatFlow=duty),
    }
    session, events = _Session(), []
    door = Door(
        session,
        lambda word, name: objects[(word, name)],
        tmp_path,
        registry=load_registry(),
        defaults=load_defaults(),
        log=lambda e, r: events.append((e, r)),
        release_deadline_s=60.0,
    )
    dropped = [
        {
            "spec": None,
            "line": 7,
            "target": {"word": "stream", "name": "S9", "variable": "MolarFlow"},
        },
        {
            "spec": None,
            "line": 8,
            "target": {"word": "energy_stream", "name": "Q-1", "variable": "HeatFlow"},
        },
        {"spec": "Reflux Ratio", "line": 9, "target": None},  # switched off, not erased
    ]
    assert stg.erase_dropped(door, door.lookup, dropped, door.log) == 2
    assert flow.erased == 1 and duty.erased == 1 and session.holds == 1
    lines = [
        json.loads(x)
        for x in (tmp_path / "write_log.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    assert [(x["object_kind"], x["member"], x["ref"]) for x in lines] == [
        ("real_variable", "Erase", "fork_build line 7"),
        ("real_variable", "Erase", "fork_build line 8"),
    ]
    assert ("fork_build_erased", {"count": 2, "lines": [7, 8]}) in events


def test_a_dropped_write_the_stage_cannot_free_stops_before_hysys(chain, monkeypatch):
    real = stg.d0_driver.read_fork_build

    def with_a_duty(path):
        build = real(path)
        build.writes.append(
            {"member": "DutyValue", "line": 99, "code": 'units["E-1"].DutyValue = 5.0'}
        )
        return build

    monkeypatch.setattr(stg.d0_driver, "read_fork_build", with_a_duty)
    code = command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)
    assert code == command.EXIT["named_stop"]
    stop = json.loads((chain.folder / "questions.json").read_text(encoding="utf-8"))
    assert stop["stop"] == "dropped_fork_write"
    assert [q["id"] for q in stop["questions"]] == ["q_fork_write_line_99"]
    assert "5.0" not in json.dumps(stop)
    assert not list((chain.folder / "loop").glob("*/work.hsc"))  # nothing opened


def test_a_missing_molecular_weight_is_a_named_stop_before_any_write(chain):
    chain.hooks.loop["properties"] = lambda session, components: {
        c: {"tb_C": BOILING_POINTS_C[c], "mw": None, "source": "the stand-in"}
        for c in components
    }
    code = command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)
    assert code == command.EXIT["named_stop"]
    stop = json.loads((chain.folder / "questions.json").read_text(encoding="utf-8"))
    assert stop["stop"] == "molecular_weights"
    out = next((chain.folder / "loop").glob("*/work.hsc")).parent
    assert not (out / "write_log.jsonl").exists()


def test_a_case_basis_error_in_the_start_pair_fails_the_column_part_by_its_name(
    chain,
):
    """Amendment 76, 76.4, item 2 (a): the stage once stopped by name here; the column
    part now fails with a step record named ``start_pair_basis``, and the fixed menu
    takes it."""

    class CaseBasisError(ValueError):
        pass

    def refuse(*args, **kwargs):
        raise CaseBasisError("boiling points that would give a volatility of 1")

    chain.hooks.loop["case_basis"] = SimpleNamespace(
        **{**vars(helpers.STUB_CASE_BASIS), "alpha_from_boiling_points": refuse},
        CaseBasisError=CaseBasisError,
    )
    code = command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)
    assert code == command.EXIT["unsolved"]
    assert not (chain.folder / "questions.json").exists()
    out = next((chain.folder / "loop").glob("*/work.hsc")).parent
    records = [
        json.loads(p.read_text(encoding="utf-8"))
        for p in sorted((out / "steps").glob("*.json"))
    ]
    column = [r for r in records if r.get("step") == "column"]
    assert column and all(
        r["error"]["code"] == "start_pair_basis" and "volatility" in r["error"]["text"]
        for r in column
    )


def test_the_column_runs_no_specification_during_the_pre_round(chain):
    """Review 3, should-fix 8 (c): every specification off before the pre-round's
    release, the reset after it, then the start pair with its goals under one hold."""
    assert command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks) == 0
    events = _log(chain.folder)
    names = [e["event"] for e in events]
    reads = [e for e in events if e["event"] == "active_specs"]
    assert reads[0]["read"] == [] and reads[0]["wanted"] == []
    assert names.index("column_feed") < names.index("column_reset")
    start = [e for e in reads if e["wanted"]]
    assert start and start[0]["read"] == start[0]["wanted"]
    assert names.index("column_reset") < events.index(start[0])


def test_the_fork_writes_are_recorded_by_line_and_member_only(tmp_path):
    arguments = stg.d0_driver.D0Arguments(
        {},
        [],
        "SRK",
        {},
        {},
        [],
        [
            {
                "member": "SetValue",
                "line": 3,
                "code": 'x.Temperature.SetValue(612.5, "C")',
            }
        ],
    )
    assert arguments.record()["fork_writes"] == [{"line": 3, "member": "SetValue"}]


def test_a_mass_feed_is_converted_with_the_weights_read():
    """Review 3, should-fix 9: through case_basis.mass_to_molar_feed (here the stub)."""
    case = SimpleNamespace(feeds={"Feed Stream": "F-1"})
    by_slot = {
        "F-1:molar_flow": {
            "id": "f1",
            "quantity": "flow",
            "value": 100.0,
            "unit": "kg/h",
        },
        "F-1:composition": {
            "id": "c1",
            "quantity": "composition",
            "value": {"A": 0.5, "B": 0.5},
            "unit": "fraction",
            "basis": "mass",
        },
    }
    events = []
    done = stg.molar_feeds(
        case,
        by_slot,
        {"A": 10.0, "B": 40.0},
        helpers.STUB_CASE_BASIS,
        lambda e, r: events.append((e, r)),
    )
    assert done == ["F-1"]
    flow, comp = by_slot["F-1:molar_flow"], by_slot["F-1:composition"]
    assert (flow["id"], flow["unit"]) == ("f1", "kmol/h")
    assert flow["value"] == pytest.approx(100.0 * 0.5 / 10.0 + 100.0 * 0.5 / 40.0)
    assert (comp["id"], comp["basis"]) == ("c1", "mole")
    assert comp["value"] == pytest.approx({"A": 0.8, "B": 0.2})
    assert events == [
        (
            "feeds_converted",
            {
                "feeds": ["F-1"],
                "entries": {
                    "F-1:molar_flow": {"value": flow["value"], "unit": "kmol/h"},
                    "F-1:composition": {"value": comp["value"], "unit": "fraction"},
                },
            },
        )
    ]
    molar = {"F-1:molar_flow": {"id": "f1", "value": 5.0, "unit": "kmol/h"}}
    assert stg.molar_feeds(case, molar, {}, helpers.STUB_CASE_BASIS, print) == []


def _composition_entry(value, basis="mole"):
    return {
        "id": "c1",
        "quantity": "composition",
        "value": value,
        "unit": "fraction",
        "basis": basis,
    }


def test_a_composition_meets_the_case_names_before_a_mass_feed_is_converted():
    """Review of daf0f909, should-fix 2: the molecular weights are read by the case's
    names, which HYSYS may spell otherwise than the sheet, so a mass feed stopped with
    no weight for its name. A composition's names are met to the case's order first (by
    name, else by ``component_key``), in an entry that keeps its id, and the feed is
    converted with the weights of those names."""
    case = SimpleNamespace(
        feeds={"Feed Stream": "F-1"}, component_order=["Alpha", "BiPhenyl"]
    )
    by_slot = {
        "F-1:molar_flow": {
            "id": "f1",
            "quantity": "flow",
            "value": 100.0,
            "unit": "kg/h",
        },
        "F-1:composition": _composition_entry({"Alpha": 0.5, "Biphenyl": 0.5}, "mass"),
    }
    events = []

    def log(event, record):
        events.append((event, record))

    assert stg.feed_compositions(case, by_slot, log) == ["F-1:composition"]
    comp = by_slot["F-1:composition"]
    assert (comp["id"], comp["basis"]) == ("c1", "mass")
    assert comp["value"] == {"Alpha": 0.5, "BiPhenyl": 0.5}
    assert events == [
        (
            "composition_names",
            {
                "slots": ["F-1:composition"],
                "entries": {"F-1:composition": {"Alpha": 0.5, "BiPhenyl": 0.5}},
            },
        )
    ]
    weights = {"Alpha": 10.0, "BiPhenyl": 40.0}
    assert stg.molar_feeds(case, by_slot, weights, helpers.STUB_CASE_BASIS, log) == [
        "F-1"
    ]
    comp = by_slot["F-1:composition"]
    assert (comp["id"], comp["basis"]) == ("c1", "mole")
    assert comp["value"] == pytest.approx({"Alpha": 0.8, "BiPhenyl": 0.2})
    assert comp["converted"].startswith("its component names met to the case's order")
    assert "; then case_basis.mass_to_molar_feed" in comp["converted"]


def test_a_composition_named_as_the_case_names_it_is_left_as_it_is():
    """The names of the case, a component at zero among them: the entry stays the same
    object, and nothing is logged."""
    case = SimpleNamespace(
        feeds={"Feed Stream": "F-1"}, component_order=["Alpha", "Beta"]
    )
    entry = _composition_entry({"Alpha": 1.0, "Beta": 0.0})
    by_slot = {"F-1:composition": entry, "F-1:temperature": {"id": "t1", "value": 30.0}}
    events = []
    assert stg.feed_compositions(case, by_slot, lambda *e: events.append(e)) == []
    assert by_slot["F-1:composition"] is entry and events == []


def test_a_composition_that_names_a_component_the_case_lacks_stops_the_stage():
    """Review of daf0f909, nit 4: an answer whose names meet no component of the case
    gives no vector; the fallback left its slot to a question that a run with the agents
    on did not stop for. The stage stops now, named, with a question, before the fill."""
    case = SimpleNamespace(
        feeds={"Feed Stream": "F-1"}, component_order=["Alpha", "Beta"]
    )
    by_slot = {"F-1:composition": _composition_entry({"Alpha": 0.4, "Gamma": 0.6})}
    with pytest.raises(stg.LoopStop) as stop:
        stg.feed_compositions(case, by_slot, print)
    assert stop.value.code == "composition_names"
    assert str(stop.value) == (
        "the composition of 'F-1' (answer 'c1') gives no vector in the case's component"
        " order: 'Gamma' meets no component of the case's order ['Alpha', 'Beta']"
    )
    assert [q["id"] for q in stop.value.questions] == ["q_F-1_composition_names"]


# -- review 4 ----------------------------------------------------------------------------


def test_a_round_0_value_that_does_not_land_starts_a_free_round(chain, monkeypatch):
    """STRUCTURE.md 6.1: round 0's pass test fails when a write reads back different;
    with the agents on, the builder gets a free round (here it stops)."""
    from sketch2sim.optim.spec_loop import writer

    real = writer.Door.read_back

    def differs(self, proposal):
        record, ok = real(self, proposal)
        if proposal.slot.endswith(":splits"):
            return record, False  # the tee's split reads back different
        return record, ok

    monkeypatch.setattr(writer.Door, "read_back", differs)
    code = command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)
    assert code == command.EXIT["unsolved"]
    out = next((chain.folder / "loop").glob("*/loop_result.json")).parent
    result = json.loads((out / "loop_result.json").read_text(encoding="utf-8"))
    assert not result["solved"] and _loop_end(chain)["last_part"] == "round0"
    assert result["free_rounds"] == "on" and result["rounds"] == 1
    assert "the builder stopped" in result["stop_reason"]
    assert result["call_ids"] == ["reader-1", "A1-2", "builder-3"]
    rounds = _jsonl(out / "rounds.jsonl")
    assert [(r["part"], r["action"], r["by"]) for r in rounds] == [
        ("round0", "fixed", "code"),
        ("round0", "stop", "llm"),
    ]
    assert _passes(chain)[0]["detail"]["failed_slots"] == [f"{TEE}:splits"]
    assert rounds[1]["call_id"] == "builder-3"
    # the builder's call saw the part, its pass test and the slots it may write
    asked = chain.hooks.loop["run_agent"].calls[-1]
    assert asked["schema"] == "free_round_action" and asked["budget_s"] > 0
    prompt = json.loads(asked["prompt"])
    assert prompt["part"] == "round0" and f"{TEE}:splits" in prompt["slots"]
    assert prompt["pass_test"]["failed_slots"] == [f"{TEE}:splits"]
    assert not list((chain.folder / "loop").glob("*/built.hsc"))


def test_the_converted_answers_are_recorded_and_citable():
    from sketch2sim.optim.spec_loop.case import SlotAnswers

    mapped = SlotAnswers(
        by_slot={
            "F-1:molar_flow": {
                "id": "f1",
                "value": 6.25,
                "unit": "kmol/h",
                "converted": "case_basis.mass_to_molar_feed",
            },
            "F-1:temperature": {"id": "t1", "value": 50.0, "unit": "C"},
        },
        converted={
            "p1": {
                "id": "p1",
                "value": 1101.3,
                "unit": "kPa",
                "converted": "case_basis.to_kpa_abs",
            }
        },
    )
    assert sorted(mapped.converted_entries()) == ["f1", "p1"]
    assert mapped.record()["converted"] == {
        "f1": {
            "value": 6.25,
            "unit": "kmol/h",
            "converted": "case_basis.mass_to_molar_feed",
        },
        "p1": {"value": 1101.3, "unit": "kPa", "converted": "case_basis.to_kpa_abs"},
    }


def test_a_round_0_write_that_fails_ends_unsolved_under_the_fixed_menu(
    chain, monkeypatch
):
    """6.5, case (a): with the agents off, round 0 fails its pass test; the fixed menu
    replaces the working case by the checkpoint d0 and writes round 0 again, which fails
    again; the cap raised once does not count as round 0; the build ends unsolved."""
    from sketch2sim.optim.spec_loop import writer

    real = writer.Door.write

    def write(self, items, **kw):
        result = real(self, items, **kw)
        # round 0's values (by the fill's origin), not the column's preparation, which
        # the write log labels round 0 too since review T9-r, finding 5 (by "rule")
        if kw.get("part") == "round0" and kw.get("by") != "rule" and result.lines:
            line = dict(result.lines[0], ok=False, error={"class": "Injected"})
            result.lines[0] = line
        return result

    monkeypatch.setattr(writer.Door, "write", write)
    del chain.hooks.loop["run_agent"]
    code = command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)
    assert code == command.EXIT["unsolved"]
    out = next((chain.folder / "loop").glob("*/loop_result.json")).parent
    result = json.loads((out / "loop_result.json").read_text(encoding="utf-8"))
    assert not result["solved"] and _loop_end(chain)["last_part"] == "round0"
    assert result["stop_reason"] == "the fixed menu ended on part round0"
    rounds = _jsonl(out / "rounds.jsonl")
    assert [r["action"] for r in rounds] == [
        "fixed",
        "reset_and_run",
        "raise_cap_once",
        "stop",
    ]
    passes = _passes(chain)
    assert [r["action"] for r in passes] == [r["action"] for r in rounds]
    assert all(not r["passed"] and r["detail"]["failed_slots"] for r in passes)
    resets = [e for e in _log(chain.folder) if e["event"] == "reset"]
    assert [e["checkpoint"] for e in resets] == ["d0"]
    assert set(_loop_end(chain)["checkpoints"]) == {"d0"}
    assert not (out / "built.hsc").exists()
    assert not list((out / "steps").glob("*.json"))  # the column part never began


@pytest.mark.parametrize(
    ("where", "calls", "reason", "part"),
    [
        ("molar_feeds", [], "deadline before the parts", None),
        (
            "prepare_column",
            ["reader-1", "A1-2"],
            "a deadline: SessionTimeout",
            "round0",
        ),
        ("start_column", ["reader-1", "A1-2"], "a deadline: SessionTimeout", "column"),
    ],
)
def test_a_deadline_ends_the_stage_unsolved(
    chain, monkeypatch, where, calls, reason, part
):
    """Review 4 (STRUCTURE.md 6.4): a release past its deadline, before the parts or
    inside one (round 0's, or the column step's), ends the stage unsolved, with the
    reason and the calls made in loop_result.json."""
    from sketch2sim.optim.hysys import SessionTimeout

    def times_out(*args, **kwargs):
        raise SessionTimeout("the release had not settled in 120 s")

    monkeypatch.setattr(stg, where, times_out)
    code = command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)
    assert code == command.EXIT["unsolved"]
    out = next((chain.folder / "loop").glob("*/loop_result.json")).parent
    result = json.loads((out / "loop_result.json").read_text(encoding="utf-8"))
    assert not result["solved"] and result["rounds"] == 0
    assert result["stop_reason"].startswith(reason), result["stop_reason"]
    assert _loop_end(chain)["last_part"] == part
    assert result["call_ids"] == calls and result["calls_used"] == len(calls)
    assert result["inputs"]["d0"]["sha256"]
    # amendment 26, 26.4, item 7: the answers that the run does not use, here too
    assert [u["id"] for u in result["answers_unused"]] == ["a17", "a20", "a22"]
    # no reaction part ran, so no bed is listed off its band (85.3, (r4))
    assert result["beds_off_band"] == {}


def test_without_case_basis_round_0_is_written_and_read_back_then_it_stops(
    chain, monkeypatch
):
    """Task 6 (P4) before merge 1: the pre-round goes through the door; the start pair,
    which needs case_basis, is a named stop. The absence is made here, so that the test
    holds on a tree that has case_basis.py too (sprint/int-gen-1)."""
    import sys

    import sketch2sim.optim

    del chain.hooks.loop["case_basis"]
    monkeypatch.setitem(sys.modules, "sketch2sim.optim.case_basis", None)
    monkeypatch.delattr(sketch2sim.optim, "case_basis", raising=False)
    code = command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)
    assert code == command.EXIT["named_stop"]
    stop = json.loads((chain.folder / "questions.json").read_text(encoding="utf-8"))
    assert stop["stop"] == "case_basis_missing"
    out = next((chain.folder / "loop").glob("*/write_log.jsonl")).parent
    lines = _jsonl(out / "write_log.jsonl")
    round0 = [x for x in lines if x["part"] == "round0"]
    assert round0 and all(x["ok"] for x in round0)
    assert any(x["read_back_ok"] is True for x in round0)


def test_a_final_pair_out_of_reach_at_a_held_reflux_ratio_ends_unsolved(chain):
    """P8's failure class (try 2 on HYSYS): the start pair converges, the final pair
    (purity with the start's reflux ratio held) cannot be met, and the fixed menu,
    which changes no value, cannot repair it. Since amendment 85, 85.3, (r2), the
    switch takes the ramp's start (here the product stream's fraction); it does not
    converge, so each call stops as ``purity_ramp_stopped`` with the column set back
    on its start pair, converged, and the run's result names that first stop. Since
    amendment 89, 89.3, item 4, a rule's call takes the next purity pair of the brief's
    order where the ramp stops, so here purity with the distillate rate is out of reach
    too: each call tries both pairs, and its result names each."""
    chain.fake.out_of_reach = [
        ("Benzene Purity", "Reflux Ratio"),
        ("Benzene Purity", "Distillate Rate"),
    ]
    del chain.hooks.loop["run_agent"]
    code = command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)
    assert code == command.EXIT["unsolved"]
    out = next((chain.folder / "loop").glob("*/loop_result.json")).parent
    result = json.loads((out / "loop_result.json").read_text(encoding="utf-8"))
    assert result["active_pair"] == ["reflux_ratio", "distillate_rate"]
    assert _loop_end(chain)["last_part"] == "column"
    rounds = _jsonl(out / "rounds.jsonl")
    assert [r["action"] for r in rounds if r["part"] == "column"] == [
        "fixed",
        "reset_and_run",
        "raise_cap_once",
        "stop",
    ]
    assert _passes(chain)[-1]["detail"]["final_pair_active"] is False
    assert _passes(chain)[-1]["detail"]["converged"] is True
    steps = sorted(
        (out / "steps").glob("*_column.json"), key=lambda p: int(p.name.split("_")[0])
    )
    records = [json.loads(p.read_text("utf-8")) for p in steps]
    # the start pair, then on each pair the switch that does not converge and the set
    # back; the column stood converged on the start pair after the first set back, so
    # no run more before the second switch (89.3, item 4): five runs
    assert [r["result"]["runs"] for r in records] == [5, 5, 5]
    assert all(
        [t["pair"] for t in r["result"]["pairs_tried"]]
        == [["purity", "reflux_ratio"], ["purity", "distillate_rate"]]
        for r in records
    )
    assert all(
        r["result"]["pairs_tried"][0]["start_set_back"]
        == {"took": True, "converged": True, "run": False}
        for r in records
    )
    assert [r["error"]["code"] for r in records] == [column_step.RAMP_STOPPED] * 3
    assert all(r["result"]["ramp"]["set_back"] is True for r in records)
    assert all(r["result"]["converged"] for r in records)
    assert not any(r["result"]["final_pair_active"] for r in records)
    assert [r["by"] for r in records] == ["rule", "rule", "fallback"]
    assert [r["params"]["iteration_cap"] for r in records] == [1000, 1000, 10000]
    stop = result["unsolved"]["first_column_stop"]
    assert (stop["code"], stop["part"]) == (column_step.RAMP_STOPPED, "column")


# -- R-S1's request 13 (a), 2 December: the utility of a heater or cooler after the solve ---


def _workbook_utilities():
    from sketch2sim.optim.spec_loop import d0_driver

    return d0_driver.utilities_from_workbook(loader.read_workbook(loader.TEMPLATE_PATH))


PROVISIONAL = {
    "rule": "utility_without_outlet",
    "unit": "E-103",
    "kind": "heating",
    "utility": "Fired Heat",
    "reason": "DEFAULT utility_without_outlet: provisional",
    "provisional": True,
}
FIRED = {
    "utility": "Fired Heat",
    "hysys_utility_tag": "Fired Heat (1000)",
    "needs_tag": True,
    "hysys_name": "Q-E-103",
}


def test_a_provisional_utility_is_chosen_again_from_the_solved_outlet():
    """D0 tagged the heater by the provisional rule (no outlet was answered before round
    0); the export, which the cost reads, takes the rule on the solved outlet."""
    rows, dT_min = _workbook_utilities()
    entry = stg.energy_stream_entry(
        "Q-E-103", FIRED, PROVISIONAL, [90.0], utilities=rows, dT_min=dT_min
    )
    assert entry["hysys_name"] == "Q-E-103" and entry["utility"] == "LP Steam"
    assert "utility_by_temperature" in entry["rule"]
    # D0's record keeps the provisional tag (A-S2's screening CapEx reads it): named
    assert entry["d0_tag"] == {
        "utility": "Fired Heat",
        "rule": "utility_without_outlet",
        "provisional": True,
    }
    cooler = {**PROVISIONAL, "unit": "E-105", "kind": "cooling"}
    cold = stg.energy_stream_entry(
        "Q-E-105", FIRED, cooler, [38.0], utilities=rows, dT_min=dT_min
    )
    assert cold["utility"] == "Refrigeration"
    assert (
        stg.energy_stream_entry(
            "Q-E-105", FIRED, cooler, [60.0], utilities=rows, dT_min=dT_min
        )["utility"]
        == "Cooling Water"
    )


def test_an_answered_utility_passes_and_a_provisional_one_is_never_kept_unchosen():
    """The review of request 13, item 5: before, an unread outlet or an outlet no
    utility reaches kept the provisional utility, and the cost priced it silently."""
    rows, dT_min = _workbook_utilities()
    answered = {
        "rule": "utility_by_temperature",
        "unit": "E-103",
        "utility": "LP Steam",
    }
    steam = {**FIRED, "utility": "LP Steam", "hysys_utility_tag": "LP Steam"}
    assert stg.energy_stream_entry(
        "Q-E-103", steam, answered, [90.0], utilities=rows, dT_min=dT_min
    ) == {"hysys_name": "Q-E-103", "utility": "LP Steam"}
    with pytest.raises(stg.LoopStop) as stop:
        stg.energy_stream_entry(
            "Q-E-103", FIRED, PROVISIONAL, [None], utilities=rows, dT_min=dT_min
        )
    assert stop.value.code == "outlet_not_read"
    assert stop.value.questions[0]["about"] == "E-103"
    no_fire = {k: v for k, v in rows.items() if k != "Fired Heat"}
    with pytest.raises(stg.d0_driver.NoUtility) as stop:  # 300 C: above every steam
        stg.energy_stream_entry(
            "Q-E-103", FIRED, PROVISIONAL, [300.0], utilities=no_fire, dT_min=dT_min
        )
    assert stop.value.questions[0]["about"] == "E-103"


# -- task 9: the parts of STRUCTURE.md 6.1, the free rounds and the open book ---------------


def _split_reads_back_different(monkeypatch):
    """The tee's split reads back different: round 0 fails its pass test."""
    from sketch2sim.optim.spec_loop import writer

    real = writer.Door.read_back

    def differs(self, proposal):
        record, ok = real(self, proposal)
        return (record, False) if proposal.slot.endswith(":splits") else (record, ok)

    monkeypatch.setattr(writer.Door, "read_back", differs)


def _result(chain) -> tuple[Path, dict]:
    out = next((chain.folder / "loop").glob("*/loop_result.json")).parent
    return out, json.loads((out / "loop_result.json").read_text(encoding="utf-8"))


def test_a_free_round_of_the_builder_writes_the_open_tee_and_the_build_solves(chain):
    """6.1 and 6.3: A1 leaves the tee's split open, so the open loop fails its pass test;
    the builder's free round writes the split through the door (the estimate cites its
    call) and the build solves."""
    write = {
        **STOP,
        "action": "write",
        "reason": "the tee from the overhead is open: its split is not known",
        "expect": "the flowsheet solves",
        "proposals": [
            {
                "slot_id": f"{TEE}:splits",
                "value": None,
                "values": [0.8, 0.2],
                "unit": "",
                "source": "llm",
                "ref": "",
                "reason": "a made-up split of the stand-in",
            }
        ],
    }
    chain.hooks.loop["run_agent"] = Harness(split=None, free=[write])
    code = command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)
    assert code == 0
    out, result = _result(chain)
    assert result["solved"] and result["rounds"] == 1
    assert result["call_ids"] == ["reader-1", "A1-2", "builder-3"]
    rounds = _jsonl(out / "rounds.jsonl")
    assert [(r["part"], r["action"], r["by"]) for r in rounds] == [
        ("round0", "fixed", "code"),
        ("round0", "passed", "code"),
        ("column", "fixed", "code"),
        ("column", "passed", "code"),
        ("open_loop", "fixed", "code"),
        ("open_loop", "write", "llm"),
        ("open_loop", "passed", "code"),
        ("done", "fixed", "code"),
    ]
    loop = [r for r in _passes(chain) if r["part"] == "open_loop"]
    assert [(r["action"], r["passed"]) for r in loop] == [
        ("fixed", False),
        ("write", True),
    ]
    assert rounds[5]["call_id"] == "builder-3"
    lines = _jsonl(out / "write_log.jsonl")
    split = [x for x in lines if x["object_name"] == "Tee from V-102 (overhead)"]
    assert [(x["by"], x["call_id"], x["ok"]) for x in split] == [
        ("builder", "builder-3", True)
    ]
    written = [
        p
        for p in _jsonl(out / "proposals.jsonl")
        if p["object_name"] == "Tee from V-102 (overhead)"
    ]
    assert [(p["source"], p["ref"]) for p in written] == [("llm", "builder-3")]
    assert (out / "built.hsc").is_file()


def test_the_builders_call_of_the_column_step_passes_the_column_part(
    chain, monkeypatch
):
    """Review T9-r, finding 1: a free round's params hold scalars only, and the column
    step takes its pairs and start goals in the flat form (``column_step.from_flat``).
    The rule's final pair is out of reach at the held reflux ratio; the builder keeps the
    rule's start goals, moves the final pair to purity with the distillate rate, and the
    build solves. The order of amendment 89, 89.3, item 4 is cut here to the rule's
    first pair (``column_step.next_pairs`` gives none), so that the builder's call is
    the one that moves the final pair."""
    chain.fake.out_of_reach = [("Benzene Purity", "Reflux Ratio")]
    monkeypatch.setattr(column_step, "next_pairs", lambda *args, **kwargs: [])
    shown = []

    def call(prompt):
        shown.append(json.loads(prompt))
        start = json.loads(
            next((chain.folder / "loop").glob("*/start_pair.json")).read_text("utf-8")
        )
        return {
            **STOP,
            "action": "call_step",
            "reason": "the purity is out of reach at the start's reflux ratio",
            "expect": "the column converges with the purity and the distillate rate",
            "step": "column",
            "params": [
                {"name": "start_pair", "value": "reflux_ratio+distillate_rate"},
                {"name": "final_pair", "value": "purity+distillate_rate"},
                {"name": "start_goal_reflux_ratio", "value": start["reflux_ratio"]},
                {
                    "name": "start_goal_distillate_rate",
                    "value": start["distillate_kgmole_h"],
                },
                {"name": "iteration_cap", "value": 1000.0},
            ],
        }

    chain.hooks.loop["run_agent"] = Harness(free=[call])
    code = command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)
    assert code == 0
    out, result = _result(chain)
    assert result["solved"] and result["rounds"] == 1
    assert result["active_pair"] == ["purity", "distillate_rate"]
    column = shown[0]["step_params"]["column"]
    assert "purity+distillate_rate" in column["final_pair"]
    assert column["iteration_cap"] == {"whole number in": [1000, 10000]}
    rounds = [r for r in _jsonl(out / "rounds.jsonl") if r["part"] == "column"]
    assert [(r["action"], r["by"]) for r in rounds] == [
        ("fixed", "code"),
        ("call_step", "llm"),
        ("passed", "code"),
    ]
    column_passes = [r for r in _passes(chain) if r["part"] == "column"]
    assert [(r["action"], r["passed"]) for r in column_passes] == [
        ("fixed", False),
        ("call_step", True),
    ]
    steps = sorted(
        (out / "steps").glob("*_column.json"), key=lambda p: int(p.name.split("_")[0])
    )
    rule, builder = (json.loads(p.read_text("utf-8")) for p in steps)
    assert rule["by"] == "rule" and builder["by"] == "builder"
    assert builder["call_id"] == "builder-3" and builder["ok"] is True
    # the records hold the step's own form, as the rule's call does
    assert builder["params"]["start_pair"] == ["reflux_ratio", "distillate_rate"]
    assert builder["params"]["final_pair"] == ["purity", "distillate_rate"]
    assert builder["params"]["start_goals"] == rule["params"]["start_goals"]
    assert builder["params"]["iteration_cap"] == 1000
    assert rounds[1]["answer"]["params"] == builder["params"]
    # each write and call of the builder's step is labelled with who called it (review
    # T9-r, finding 5): the column part, the free round, the builder and its call
    lines = _jsonl(out / "write_log.jsonl")
    first, last = builder["write_seq"]
    labels = {
        (x["part"], x["round"], x["by"], x["call_id"])
        for x in lines
        if first <= x["seq"] <= last
    }
    assert labels == {("column", 1, "builder", "builder-3")}
    # the column's preparation inside round 0's action: part column, round 0, as on
    # Wednesday's run, so that every line of part round0 reads back (request 4, (a))
    caps = [x for x in lines if x["member"] == "MaximumIterations"]
    assert (caps[0]["part"], caps[0]["round"], caps[0]["by"]) == ("column", 0, "rule")
    goals = [
        p
        for p in _jsonl(out / "proposals.jsonl")
        if p["ref"] == "builder-3" and p["object_kind"] == "column_specification"
    ]
    assert {p["source"] for p in goals} == {"llm"} and len(goals) == 2
    assert (out / "built.hsc").is_file()


def test_a_reset_to_d0_and_one_write_do_not_pass_round_0(chain, monkeypatch):
    """Review T9-r, finding 2: the tee's split reads back different once; the builder
    resets to ``d0`` (the case holds none of round 0's values then) and writes the split
    alone. Round 0 does not pass on that one write: every other slot of it is missing,
    and no checkpoint ``round0`` is saved from D0's case."""
    from sketch2sim.optim.spec_loop import writer

    real, seen = writer.Door.read_back, []

    def differs_once(self, proposal):
        record, ok = real(self, proposal)
        if proposal.slot.endswith(":splits") and not seen:
            seen.append(proposal.slot)
            return record, False
        return record, ok

    monkeypatch.setattr(writer.Door, "read_back", differs_once)
    reset = {
        **STOP,
        "action": "reset",
        "reason": "start again from the case as opened",
        "expect": "a clean case",
        "checkpoint": "d0",
    }
    write = {
        **STOP,
        "action": "write",
        "reason": "the split read back different",
        "expect": "round 0 passes",
        "proposals": [
            {
                "slot_id": f"{TEE}:splits",
                "value": None,
                "values": [0.8, 0.2],
                "unit": "",
                "source": "llm",
                "ref": "",
                "reason": "a made-up split of the stand-in",
            }
        ],
    }
    chain.hooks.loop["run_agent"] = Harness(free=[reset, write])
    code = command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)
    assert code == command.EXIT["unsolved"]
    out, result = _result(chain)
    rounds = _jsonl(out / "rounds.jsonl")
    assert [(r["part"], r["action"]) for r in rounds] == [
        ("round0", "fixed"),
        ("round0", "reset"),
        ("round0", "write"),
        ("round0", "stop"),
    ]
    passes = _passes(chain)
    assert [r["passed"] for r in passes] == [False, False, False, False]
    missing = passes[2]["detail"]["missing_slots"]
    assert missing and f"{TEE}:splits" not in missing
    assert passes[2]["detail"]["failed_slots"] == []
    assert set(_loop_end(chain)["checkpoints"]) == {"d0"}
    assert result["stop_reason"].startswith("the builder stopped")


def test_a_reset_opens_the_checkpoint_it_copies(chain):
    """The column part fails after its own column step; the builder resets to
    ``round0``, the checkpoint of the last part that passed (amendment 82, 82.4, (p3): a
    reset goes no further back): the working case is opened again, and it is round 0's,
    its specifications and values as round 0's checkpoint saved them. That the stand-in
    opens a file as the save that wrote it (review T9-r, finding 7) is read by
    :func:`test_the_stand_in_opens_a_file_as_the_save_that_wrote_it`: here round 0's
    checkpoint is also the working case's last save, so this test cannot tell the two
    apart (the review of (p1) to (p3), finding 1). Both purity pairs are out of reach
    here, so that the rule's order of amendment 89, 89.3, item 4 does not pass the part
    before the builder's round."""
    chain.fake.out_of_reach = [
        ("Benzene Purity", "Reflux Ratio"),
        ("Benzene Purity", "Distillate Rate"),
    ]
    reset = {
        **STOP,
        "action": "reset",
        "reason": "start again from the case as round 0 left it",
        "expect": "a clean case",
        "checkpoint": "round0",
    }
    chain.hooks.loop["run_agent"] = Harness(free=[reset])
    code = command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)
    assert code == command.EXIT["unsolved"]
    out, _ = _result(chain)
    data = (out / "checkpoints" / "round0.hsc").read_bytes()
    token = data.split(b"saved by FakeSpecFlowsheet ", 1)[1][:6].decode("ascii")
    round0 = chain.fake.saved[f"token:{token}"]
    events = [e["event"] for e in _log(chain.folder)]
    assert "column_step" in events[: events.index("reset")]
    assert chain.fake.opened[-1].endswith("work.hsc")
    assert chain.fake.specs == round0["specs"]
    assert chain.fake.values == round0["values"]
    resets = [e for e in _log(chain.folder) if e["event"] == "reset"]
    assert [e["checkpoint"] for e in resets] == ["round0"]


def test_the_stand_in_opens_a_file_as_the_save_that_wrote_it(tmp_path):
    """Review T9-r, finding 7, read directly (the review of (p1) to (p3), finding 1): the
    stand-in opens a file as the save that wrote it, not as the last save under the
    file's path, so a checkpoint copied over the working case opens as the checkpoint."""
    fake = FakeSpecFlowsheet()
    first, work = tmp_path / "first.hsc", tmp_path / "work.hsc"
    work.write_bytes(b"a stand-in case")
    fake.open(str(work))
    name = next(iter(fake.specs))
    fake.values[("a stream", "a value")] = 1.0
    fake.specs[name]["active"] = True
    fake.save(str(first))
    fake.values[("a stream", "a value")] = 2.0
    fake.specs[name]["active"] = False
    fake.save(str(work))
    work.write_bytes(first.read_bytes())  # the reset's copy over the working case
    fake.open(str(work))
    assert fake.values[("a stream", "a value")] == 1.0
    assert fake.specs[name]["active"] is True


def test_with_free_rounds_off_the_fixed_menu_runs_with_the_agents_on(
    chain, monkeypatch
):
    """6.5, case (b): ``--free-rounds off``: the fixed menu; the builder is not called."""
    _split_reads_back_different(monkeypatch)
    argv = [*chain.argv, "--stage", "loop", "--free-rounds", "off"]
    assert command.main(argv, hooks=chain.hooks) == command.EXIT["unsolved"]
    out, result = _result(chain)
    assert result["free_rounds"] == "off" and result["call_ids"] == ["reader-1", "A1-2"]
    calls = chain.hooks.loop["run_agent"].calls
    assert "free_round_action" not in [c["schema"] for c in calls]
    assert [r["action"] for r in _jsonl(out / "rounds.jsonl")] == [
        "fixed",
        "reset_and_run",
        "raise_cap_once",
        "stop",
    ]
    assert result["stop_reason"] == "the fixed menu ended on part round0"


def test_three_refused_answers_switch_the_stage_back_to_the_fixed_menu(
    chain, monkeypatch
):
    """6.5, case (c): every try of the builder's call refused: the fixed menu goes on."""
    _split_reads_back_different(monkeypatch)
    bad = {**STOP, "action": "reset", "checkpoint": "no such checkpoint"}
    chain.hooks.loop["run_agent"] = Harness(free=[bad])
    assert (
        command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)
        == (command.EXIT["unsolved"])
    )
    out, result = _result(chain)
    assert result["free_rounds"] == "switched_back"
    assert [(r["action"], r["by"]) for r in _jsonl(out / "rounds.jsonl")] == [
        ("fixed", "code"),
        ("refused", "fallback"),
        ("reset_and_run", "fallback"),
        ("raise_cap_once", "fallback"),
        ("stop", "fallback"),
    ]


def test_the_drawing_goes_to_the_builder_only_in_an_open_book_run(chain, monkeypatch):
    """Section 9: ``--drawing-to-builder`` (with ``--agents on``) opens the book; every
    builder call carries the drawing: the values call of round 0 (review T9-r, finding
    4) and the free round."""
    _split_reads_back_different(monkeypatch)
    argv = [*chain.argv, "--stage", "loop", "--agents", "on", "--drawing-to-builder"]
    assert command.main(argv, hooks=chain.hooks) == command.EXIT["unsolved"]
    _, result = _result(chain)
    assert result["book"] == "open" and result["free_rounds"] == "on"
    calls = chain.hooks.loop["run_agent"].calls
    assert [(c["agent"], c["images"]) for c in calls] == [
        ("reader", 1),
        ("builder", 1),
        ("builder", 1),
    ]
    assert calls[1]["schema"] == "slot_values"
    assert calls[-1]["schema"] == "free_round_action"
    entry = _jsonl(chain.folder / "command.jsonl")[-1]
    assert entry["book"] == "open" and entry["drawing_to_builder"] is True


def test_a_closed_book_run_sends_the_builder_no_drawing(chain, monkeypatch):
    _split_reads_back_different(monkeypatch)
    assert (
        command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)
        == (command.EXIT["unsolved"])
    )
    _, result = _result(chain)
    assert result["book"] == "closed"
    calls = chain.hooks.loop["run_agent"].calls
    assert [(c["agent"], c["images"]) for c in calls] == [
        ("reader", 1),
        ("builder", 0),
        ("builder", 0),
    ]


def test_the_drawing_to_the_builder_needs_the_agents_and_web_is_refused(chain, capsys):
    argv = [*chain.argv, "--stage", "loop"]
    assert (
        command.main([*argv, "--drawing-to-builder"], hooks=chain.hooks)
        == (command.EXIT["refused"])
    )
    assert "--drawing-to-builder needs --agents on" in capsys.readouterr().err
    assert (
        command.main([*argv, "--agents", "on", "--web"], hooks=chain.hooks)
        == (command.EXIT["refused"])
    )
    assert "--web" in capsys.readouterr().err
    assert not (chain.folder / "loop").exists()


@pytest.mark.parametrize(
    ("change", "code"),
    [
        ({"recycles": [{"name": "RCY-1"}]}, "long_order"),
        (
            {"structure_operations": {"PFR-100": {"type": "pfreactorop", "ports": {}}}},
            "reaction_part",
        ),
    ],
)
def test_the_orders_the_stage_does_not_build_are_named_stops(change, code):
    record = {
        "recycles": [],
        "structure_operations": {"T-101": {"type": "distillation", "ports": {}}},
    }
    stg.stop_on_other_order(record)  # the short order without a reaction part: built
    with pytest.raises(stg.LoopStop) as stop:
        stg.stop_on_other_order({**record, **change})
    assert stop.value.code == code


def test_a_d0_record_with_a_recycle_stops_before_hysys(chain, monkeypatch):
    # R-S1's recycle_step is not on this tree; where it is (a merge), it stays out here:
    # this test is the stop on a missing module (test_spec_loop_long_order.py builds it)
    monkeypatch.setattr(stg, "_import_step", lambda name: None)
    path = next((chain.folder / "d0").glob("*/d0_record.json"))
    record = json.loads(path.read_text(encoding="utf-8"))
    record["recycles"] = [{"name": "RCY-1"}]
    path.write_text(json.dumps(record), encoding="utf-8")
    code = command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)
    assert code == command.EXIT["named_stop"]
    stop = json.loads((chain.folder / "questions.json").read_text(encoding="utf-8"))
    assert stop["stage"] == "loop" and stop["stop"] == "long_order"
    assert not list((chain.folder / "loop").glob("*/work.hsc"))  # nothing opened


# -- the stop product_not_overhead (amendment 20, 20.3, R1 (a); amendment 21A, 21A.1,
# point 2): neutral ids (the column Q1 and units Q2 and on, streams W1 and on with their
# names N1 and on, components Alpha, Beta and Gamma), no name of a development case


def _neutral_build(tmp_path, products, *, units=(), connections=()):
    """A fork build of one column Q1 fed by W1, in the template's form, read by
    ``d0_driver.read_fork_build``. ``products`` are Q1's (stream, role) pairs; ``units``
    are (key, type) pairs and ``connections`` (unit, stream, role) triples after Q1."""
    streams = {"W1"} | {s for s, _ in products} | {s for _, s, _ in connections}
    lines = [helpers.SCRIPT_HEAD, "units = {}"]
    lines.append("add_unit('Q1', 'N-Q1', TYPES['column_distillation'])")
    lines += [f"add_unit({k!r}, {'N-' + k!r}, TYPES[{t!r}])" for k, t in units]
    lines.append("streams = {}")
    lines += [f"add_stream({s!r}, {'N' + s[1:]!r})" for s in sorted(streams)]
    lines += [f"connect({u!r}, {s!r}, {r!r})" for u, s, r in connections]
    lines.append("connect_column_feed('Q1', 'W1')")
    lines += [f"connect_column_product('Q1', {s!r}, {r!r})" for s, r in products]
    path = tmp_path / stg.d0_driver.SCRIPT_NAME
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return stg.d0_driver.read_fork_build(path)


def _product(stream: str, component: str = "Beta") -> dict:
    return {"stream": stream, "component": component, "purity": {"value": 0.99}}


def test_a_binary_columns_heavier_component_drawn_at_the_bottom_takes_the_bottom_rule(
    tmp_path,
):
    """A binary column of Alpha and Beta, Beta the heavier, drawn from the bottoms: the
    check before HYSYS returns its role, ``bottoms``, so the column part starts it by the
    rule for a product at the bottom (``start_rule``, H6;
    ``test_spec_loop_bottom_start.py``). With nothing lighter than its light key, that
    rule's own stop, ``pure_distillate``, comes later, after round 0."""
    build = _neutral_build(tmp_path, [("W2", "distillate"), ("W3", "bottoms")])
    assert stg.overhead_draw(build, "Q1", _product("N3")) == "bottoms"


def test_a_product_that_leaves_at_the_bottom_through_a_pump_and_a_cooler_is_traced(
    tmp_path,
):
    """A column of Alpha, Beta and Gamma whose product Beta leaves at the bottom: the draw
    is traced up through the pump and the cooler to the bottoms, whose role the check
    returns (H6)."""
    build = _neutral_build(
        tmp_path,
        [("W2", "distillate"), ("W3", "bottoms")],
        units=[("Q2", "pump"), ("Q3", "cooler")],
        connections=[
            ("Q2", "W3", "single_in"),
            ("Q2", "W4", "single_out"),
            ("Q3", "W4", "single_in"),
            ("Q3", "W5", "single_out"),
        ],
    )
    assert stg.overhead_draw(build, "Q1", _product("N5")) == "bottoms"


@pytest.mark.parametrize("role", ["side_draw", "water_draw"])
def test_a_product_drawn_from_the_side_stops_by_name(tmp_path, role):
    build = _neutral_build(
        tmp_path, [("W2", "distillate"), ("W3", "bottoms"), ("W4", role)]
    )
    with pytest.raises(stg.LoopStop) as stop:
        stg.overhead_draw(build, "Q1", _product("N4"))
    assert stop.value.code == "product_not_overhead"
    assert stop.value.questions[0]["role"] == role


@pytest.mark.parametrize("role", ["distillate", "overhead_vapour"])
def test_a_product_at_the_top_passes_also_through_a_cooler(tmp_path, role):
    build = _neutral_build(
        tmp_path,
        [("W2", role), ("W3", "bottoms")],
        units=[("Q2", "cooler")],
        connections=[("Q2", "W2", "single_in"), ("Q2", "W4", "single_out")],
    )
    assert stg.overhead_draw(build, "Q1", _product("N4", "Alpha")) == role
    assert stg.overhead_draw(build, "Q1", _product("N2", "Alpha")) == role


def test_a_product_at_the_bottom_passes_the_loop_stage_to_the_bottom_rule(
    chain, tmp_path
):
    """Amendment 21A, 21A.1, point 2, with H6: the sheet's product moves to the column's
    bottoms, as its heavier key. Stage ``loop`` no longer stops before HYSYS opens: the
    column part starts the column by the rule for a product at the bottom
    (``start_rule``), and the stand-in builds it."""
    sheet = json.loads((ORACLE2 / "answers.json").read_text(encoding="utf-8"))
    bottoms = "11"  # the crop's column bottoms, S11
    sheet["product"]["stream"] = bottoms
    sheet["product"]["component"] = "Toluene"
    sheet["product"]["purity"]["location"]["label"] = bottoms
    path = tmp_path / "answers_bottom.json"
    path.write_text(json.dumps(sheet, indent=1), encoding="utf-8")
    argv = list(chain.argv)
    argv[argv.index("--answers") + 1] = str(path)
    code = command.main([*argv, "--stage", "loop"], hooks=chain.hooks)
    assert code == command.EXIT["ok"], _log(chain.folder)[-6:]
    assert not (chain.folder / "questions.json").exists()
    (path,) = (chain.folder / "loop").glob("*/start_pair.json")
    start = json.loads(path.read_text(encoding="utf-8"))
    # the product is the heavy key, at the sheet's purity in the bottoms
    assert start["side"] == "bottom"
    assert start["keys"][1] == sheet["product"]["component"]
    assert start["x_bottoms"] == sheet["product"]["purity"]["value"]
    assert (path.parent / "built.hsc").is_file()


# -- the D0 record's read terms in the claim (amendment 25, 25.1, item 9) --------------------


def _read(object_: str, name: str, member: str, unit: str, **more: Any) -> dict:
    return {"object": object_, "name": name, "member": member, "unit": unit, **more}


DUTY = _read("operation", "Feed Heater", "DutyValue", "kW")
BED = _read("operation", "Bed 1", "HeatFlow", "kW")
INLET = _read("stream", "Bed Inlet", "MolarFlow", "kgmole/h")
OUTLET = _read("stream", "Bed Outlet", "MolarFlow", "kgmole/h")
VENT = _read("stream", "Vent", "MolarFlow", "kgmole/h")
SIDE = _read(
    "stream",
    "Side Draw",
    "ComponentMolarFlowValue",
    "kgmole/h",
    components=["Light", "Heavy"],
    note="a made-up note",
)
SIDE_LIGHT = _read(
    "stream", "Side Draw", "ComponentMolarFlowValue", "kgmole/h", components=["Light"]
)
WHEN = ["base_case"]
STRUCTURE_ONLY = {
    "id": "made-up-connections",
    "kind": "structure",
    "form": "connections",
    "when": WHEN,
}
READ_TERMS = {
    "substitute_units": [
        {
            "unit_id": "H-1",
            "invariant": [
                STRUCTURE_ONLY,
                {
                    "id": "t-duty",
                    "kind": "read",
                    "form": "positive",
                    "read": DUTY,
                    "when": WHEN,
                },
                {
                    "id": "t-bed",
                    "kind": "read",
                    "form": "zero",
                    "read": BED,
                    "tolerance": {"rule": "absolute", "value": 0.5},
                    "when": WHEN,
                },
                {
                    "id": "t-balance",
                    "kind": "read",
                    "form": "balance",
                    "total": INLET,
                    "parts": [OUTLET, VENT],
                    "tolerance": {"rule": "relative", "factor": 1e-6, "of": INLET},
                    "when": WHEN,
                },
            ],
        }
    ],
    "add_outlets": [
        {
            "unit_id": "D-1",
            "invariant": [
                {
                    "id": "t-side",
                    "kind": "read",
                    "form": "zero",
                    "read": SIDE,
                    "tolerance": {
                        "rule": "relative",
                        "factor": 1e-6,
                        "of": SIDE_LIGHT,
                    },
                    "when": WHEN,
                },
                {
                    "id": "t-duty-again",
                    "kind": "read",
                    "form": "positive",
                    "read": DUTY,
                    "when": WHEN,
                },
            ],
        }
    ],
}
"""A stand-in completion block with a term of each kind that holds reads: a positive read,
a zero read with an absolute tolerance (no ``of``), a balance (its total, its parts, and a
relative tolerance whose ``of`` repeats the total), a zero read with components and a note
whose relative ``of`` names other components, a read named twice, and a structure term with
no read. The names are made up; the loop stage reads none of them."""
EXPECTED_READS = [DUTY, BED, INLET, OUTLET, VENT, SIDE, SIDE_LIGHT]


def _as_claimed(read: dict) -> dict:
    """A read in the claim's format: the gate's ``Read`` dumped as JSON."""
    return {"components": None, "note": None, **read}


def _record_with(chain, completion: dict) -> dict:
    """The stand-in's D0 record with ``completion``'s blocks in place of its own, written
    back before the loop stage reads it."""
    path = next((chain.folder / "d0").glob("*/d0_record.json"))
    record = json.loads(path.read_text(encoding="utf-8"))
    record["completion"] = {**(record.get("completion") or {}), **completion}
    path.write_text(json.dumps(record, indent=2), encoding="utf-8")
    return record


def _exported_claim(chain) -> dict:
    out = next((chain.folder / "loop").glob("*/loop_result.json")).parent
    return json.loads((out / "export" / "gate_inputs.json").read_text(encoding="utf-8"))


def test_the_d0_records_read_terms_each_once_in_the_records_order():
    record = {"completion": READ_TERMS}
    assert stg.d0_read_terms(record) == EXPECTED_READS
    # copies: the claim shares no list with the record
    assert stg.d0_read_terms(record)[5]["components"] is not SIDE["components"]


def test_a_record_with_no_read_terms_gives_an_empty_list():
    assert stg.d0_read_terms({}) == []
    assert stg.d0_read_terms({"completion": None}) == []
    only_structure = {"substitute_units": [{"invariant": [STRUCTURE_ONLY]}]}
    assert stg.d0_read_terms({"completion": only_structure}) == []
    # what is not a block, an item, a term or a read is passed over, as the checker does
    odd = [None, {"invariant": [None, {"read": "S1"}, {"parts": {"a": DUTY}}]}]
    completion = {"substitute_units": {"x": 1}, "add_outlets": odd}
    assert stg.d0_read_terms({"completion": completion}) == []
    # an absolute tolerance's ``of`` is no read term
    term = {"read": BED, "tolerance": {"rule": "absolute", "value": 1.0, "of": VENT}}
    assert stg.d0_read_terms(
        {"completion": {"add_outlets": [{"invariant": [term]}]}}
    ) == [BED]


def test_the_exported_claim_carries_the_d0_records_read_terms(chain):
    _record_with(chain, READ_TERMS)
    code = command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)
    assert code == command.EXIT["ok"], _log(chain.folder)[-6:]
    claim = _exported_claim(chain)
    assert claim["extra_reads"] == [_as_claimed(r) for r in EXPECTED_READS]
    assert len(GateInputs.model_validate(claim).extra_reads) == len(EXPECTED_READS)
    (logged,) = [e for e in _log(chain.folder) if e["event"] == "export_parts"]
    assert logged["extra_reads"] == len(EXPECTED_READS)


def test_on_a_record_with_no_read_terms_the_claim_has_none(chain):
    only_structure = [{"unit_id": "H-1", "invariant": [STRUCTURE_ONLY]}]
    _record_with(chain, {"substitute_units": only_structure, "add_outlets": []})
    code = command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)
    assert code == command.EXIT["ok"], _log(chain.folder)[-6:]
    assert _exported_claim(chain)["extra_reads"] == []


def test_the_exported_claim_passes_the_checkers_rules_a_to_c_when_the_tree_has_it(
    chain,
):
    """25.1, item 9 (ii), on A-S1's seam (amendment 26, 26.2, item 2; A-S1's note at
    e31e5a8): the claim that the real export writes, parsed by ``acceptance.check_claim``
    against the places of the same run folder (its D0 record, the fork record's unit view,
    the answers file), gives no problem line: rules (a) to (c) of R6 (the main
    flowsheet's energy streams, the names beyond them, the extra reads) with the columns,
    Recycles, feeds, products, component order and pin. Runs where the tree has the
    checker with its seam (A-S1's f7d54e2 and after; not on this branch: the test runs in
    the builds)."""
    ac = pytest.importorskip("sketch2sim.optim.acceptance")
    if not hasattr(ac, "check_claim") or not hasattr(ac, "d0_reads"):
        pytest.skip("the tree's checker has no seam check_claim with rule (c) of R6")
    record = _record_with(chain, READ_TERMS)
    code = command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)
    assert code == command.EXIT["ok"], _log(chain.folder)[-6:]
    export = next((chain.folder / "loop").glob("*/loop_result.json")).parent / "export"
    unit_view = json.loads(
        (chain.folder / "fork" / "logs" / "step7_unit_view.json").read_text(
            encoding="utf-8"
        )
    )
    answers = json.loads((ORACLE2 / "answers.json").read_text(encoding="utf-8"))
    places = ac.places_from(record, unit_view, answers)
    assert len(places.reads) == len(EXPECTED_READS)  # rule (c) has terms to hold
    _, problems = ac.check_claim(export / "gate_inputs.json", places)
    assert problems == []


# -- R-S1's step modules by their names written out (P-S1's request; amendment 25, 25.3) --


def test_r_s1s_step_modules_are_imported_by_their_names_written_out():
    """P-S1's request (its note at 08bef00 of ``sprint/p-s1-paper-tools``; amendment 25,
    25.3, item 4): P-S1's audit of imports follows only a module name written in
    the code, so ``_import_step`` names R-S1's two step modules in its imports and
    computes no module name."""
    import ast
    import inspect

    tree = ast.parse(inspect.getsource(stg._import_step))
    named = {
        (node.level, node.module, alias.name)
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom)
        for alias in node.names
    }
    assert named == {(2, None, "reaction_step"), (2, None, "recycle_step")}
    computed = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and getattr(node.func, "attr", getattr(node.func, "id", None))
        in ("import_module", "__import__")
    ]
    assert computed == []


def test_a_step_module_on_the_tree_is_found_and_one_off_it_is_none(monkeypatch):
    import sys
    import types

    import sketch2sim.optim as optim

    stand_in = types.ModuleType("sketch2sim.optim.reaction_step")
    monkeypatch.setitem(sys.modules, "sketch2sim.optim.reaction_step", stand_in)
    monkeypatch.setattr(optim, "reaction_step", stand_in, raising=False)
    assert stg._import_step("reaction_step") is stand_in
    # a module that this tree lacks (None in sys.modules: its import fails) is None
    monkeypatch.setitem(sys.modules, "sketch2sim.optim.recycle_step", None)
    monkeypatch.delattr(optim, "recycle_step", raising=False)
    assert stg._import_step("recycle_step") is None
    assert stg._import_step("no_such_step") is None


# -- a round's own HYSYS deadlines (amendment 24, 24.8, item 1) --------------------------


def test_a_column_calls_hysys_deadlines_come_from_the_step_and_the_door():
    from sketch2sim.optim.spec_loop import column_step

    w = 7.0
    run, reset = column_step.RUN_S, stg.COLUMN_S
    assert stg.column_call_s("both", w) == 4 * w + reset + 2 * run
    assert stg.column_call_s("start", w) == 3 * w + reset + run
    assert stg.column_call_s("final", w) == 2 * w + run


def test_a_rounds_hysys_deadlines_by_its_kind():
    bound = stg.RoundDeadlines(
        write_s=10.0,
        io_s=100.0,
        steps={"P": 500.0, "Q": 0.0},
        actions={"P": 300.0, "Q": 0.0},
    )
    reset, save = 200.0, 100.0  # a reset's close and open; the checkpoint after a pass
    # a free round: the longest of its actions (a write or a cap, a reset, the step)
    assert bound("P", "free") == 500.0 + save
    assert bound("Q", "free") == reset + save
    # the fixed menu: a reset and the part's action; a cap's write, or the part's raise
    assert bound("P", "reset_and_run") == reset + 300.0 + save
    assert bound("Q", "reset_and_run") == reset + save
    assert bound("P", "raise_cap_once") == reset + 300.0 + save
    assert bound("unknown", "free") == reset + save
    # a part's own action before any round (amendment 76, 76.4, item 2 (d)): no reset
    assert bound("P", "fixed") == 300.0 + save
    assert bound("Q", "fixed") == save


def round_deadlines_seen(monkeypatch) -> list:
    """The ``round_hysys_s`` that the stage gives each engine it makes."""
    import inspect

    seen = []
    real = stg.FreeRounds
    signature = inspect.signature(real)

    class Seen(real):
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            seen.append(signature.bind(*args, **kwargs).arguments["round_hysys_s"])
            super().__init__(*args, **kwargs)

    monkeypatch.setattr(stg, "FreeRounds", Seen)
    return seen


def test_the_short_order_gives_the_engine_each_rounds_hysys_deadlines(
    chain, monkeypatch
):
    from sketch2sim.optim.spec_loop import templates, writer

    seen = round_deadlines_seen(monkeypatch)
    code = command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)
    assert code == command.EXIT["ok"], _log(chain.folder)[-6:]
    (deadlines,) = seen
    (column,) = chain.record["columns"].values()  # the stand-in's one column
    trays = column.get("trays")
    release_s = templates.release_deadline_s(int(trays or 0), templates.load_defaults())
    w = release_s + writer.READ_BACK_S
    assert deadlines.write_s == w and deadlines.io_s == stg.OPEN_S
    both = stg.column_call_s("both", w)
    assert deadlines.actions == {
        "round0": stg.ROUND0_WRITES * w,
        "column": both,
        "open_loop": 0.0,
    }
    # the short order offers the column step, both halves, in each of its parts
    assert deadlines.steps == {"round0": both, "column": both, "open_loop": both}


def test_in_the_short_order_open_loop_fails_where_the_purity_goal_is_not_the_sheets(
    chain, monkeypatch
):
    """The review of b-s1-ramp, finding 1: in the short order open_loop comes after the
    one part column and reads the column as a later part does, so a purity goal left
    off the sheet's (set off it here behind the pass test's back, made up) fails it."""
    given = stg.pass_open_loop

    def spoiled(report, recycles):
        chain.fake.specs["Benzene Purity"]["goal"] = 0.5
        return given(report, recycles)

    monkeypatch.setattr(stg, "pass_open_loop", spoiled)
    code = command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)
    assert code == command.EXIT["unsolved"], _log(chain.folder)[-6:]
    verdict = [p for p in _passes(chain) if p["part"] == "open_loop"][0]
    assert verdict["passed"] is False and verdict["detail"]["solved"] is True
    assert verdict["detail"]["column_final_pair_active"] is True
    assert verdict["detail"]["column_purity_goal_is_sheet"] is False


def test_the_save_fails_a_built_case_whose_column_has_no_active_purity_spec(
    chain, monkeypatch
):
    """Amendment 82, 82.4, (p1): every part passed and the case's status reads
    solved, but the column's purity specification is not active at the save (made
    up: switched off behind the status read's back): the loop ends unsolved under
    its own name, and no built case is saved."""

    def at_save(lookup, plan):
        chain.fake.specs["Benzene Purity"]["active"] = False
        return None

    monkeypatch.setattr(stg, "unsolved_at_save", at_save)
    code = command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)
    assert code == command.EXIT["unsolved"], _log(chain.folder)[-6:]
    out = next((chain.folder / "loop").glob("*/loop_result.json")).parent
    result = json.loads((out / "loop_result.json").read_text(encoding="utf-8"))
    assert result["solved"] is False
    assert result["stop_reason"] == stg.PURITY_INACTIVE_AT_SAVE
    # loop_end logs solved as the check at the save leaves it (82.4, item 8)
    end = _loop_end(chain)
    assert end["solved"] is False and end["stop_reason"] == stg.PURITY_INACTIVE_AT_SAVE
    assert result["unsolved"]["purity_spec"] == "Benzene Purity"
    assert "Benzene Purity" not in result["unsolved"]["active_specs"]
    assert not (out / "built.hsc").exists()


def test_the_purity_check_at_the_save_keeps_the_error_of_a_column_it_cannot_read():
    """Amendment 82, 82.4, (p1), with the review of (p1) to (p3), note 3: the check at
    the save reads the column's active specifications alone, so a column that cannot be
    read fails it with the read's error, not as a column with none active (made-up
    names)."""
    case = SimpleNamespace(spec_names={"purity": "the purity"}, column="the column")

    def column(*names):
        return lambda kind, name: SimpleNamespace(
            ActiveSpecifications=SimpleNamespace(Names=names)
        )

    def gone(kind, name):
        raise RuntimeError("no column")

    assert stg.purity_inactive_at_save(column("the purity", "other"), case) is None
    assert stg.purity_inactive_at_save(column("other"), case) == {
        "purity_spec": "the purity",
        "active_specs": ["other"],
    }
    assert stg.purity_inactive_at_save(gone, case) == {
        "read_error": "RuntimeError: no column"
    }


# -- the answers a run does not use (amendment 26, 26.4, items 7 and 8) --------------------


def test_with_the_agents_off_each_answer_that_fills_no_slot_is_listed_unused(chain):
    """26.4, item 7: ``loop_result.json`` gains ``answers_unused``, one ``{"id",
    "reason"}`` for each answer of the sheet that no slot holds, no derived entry names
    and no accepted proposal cites. With the agents off the fallback cites only the
    answers that fill slots, so it lists every answer of ``slots.json``'s ``unmapped``
    (on the stand-in: three pressures of streams that fill no slot). It stops nothing."""
    del chain.hooks.loop["run_agent"]
    code = command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)
    assert code == command.EXIT["unsolved"]  # the tee stays open, as before
    out = next((chain.folder / "loop").glob("*/loop_result.json")).parent
    result = json.loads((out / "loop_result.json").read_text(encoding="utf-8"))
    slots = json.loads((out / "slots.json").read_text(encoding="utf-8"))
    assert result["answers_unused"] == [
        {"id": u["id"], "reason": u["reason"]} for u in slots["unmapped"]
    ]
    assert [u["id"] for u in result["answers_unused"]] == ["a17", "a20", "a22"]


class Recite(Harness):
    """The stand-in's A1 cites the answer a17 (a stream's pressure that fills no slot)
    for the column's top pressure, which it equals (2.5 bar): a value may cite any answer
    of the sheet that it equals."""

    def __call__(self, **kwargs):
        if kwargs["agent"] != "reader" and kwargs["schema_name"] != "free_round_action":
            import dataclasses

            given = kwargs["fallback"]

            def fallback(reason):
                return [
                    dataclasses.replace(p, ref="a17")
                    if p.slot.endswith(":top_pressure")
                    else p
                    for p in given(reason)
                ]

            kwargs = {**kwargs, "fallback": fallback}
        return super().__call__(**kwargs)


def test_with_the_agents_on_an_answer_that_an_accepted_value_cites_is_used(chain):
    """26.4, item 7, with the agents on: the values agent gets the whole sheet and may
    cite an answer that fills no slot; once its value is accepted the answer is used."""
    chain.hooks.loop["run_agent"] = Recite()
    code = command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)
    assert code == command.EXIT["ok"], _log(chain.folder)[-6:]
    out = next((chain.folder / "loop").glob("*/loop_result.json")).parent
    result = json.loads((out / "loop_result.json").read_text(encoding="utf-8"))
    assert [u["id"] for u in result["answers_unused"]] == ["a20", "a22"]
    lines = _jsonl(out / "write_log.jsonl")
    assert [x["ok"] for x in lines if x["ref"] == "a17"] == [True]


class Labels(Harness):
    """The stand-in's A1 gives the tee's split as its own estimate under a ref of its
    own choosing (part P5's model gave a label of its own), or with none."""

    def __init__(self, label):
        super().__init__()
        self.label = label

    def __call__(self, **kwargs):
        if kwargs["agent"] != "reader" and kwargs["schema_name"] != "free_round_action":
            validate = kwargs["validate"]

            def labelled(parsed):
                items = [
                    {**i, "ref": self.label} if i.get("source") == "llm" else i
                    for i in parsed["proposals"]
                ]
                return validate({**parsed, "proposals": items})

            kwargs = {**kwargs, "validate": labelled}
        return super().__call__(**kwargs)


@pytest.mark.parametrize("label", ["estimate-1", ""])
def test_a26_an_llm_value_is_written_under_its_calls_id_not_the_models_ref(
    chain, label
):
    """Amendment 26, 26.5, item 6 (a) (part P5's finding, PARTS.md row P5): whatever
    ref A1 gives its own estimate, the tee's split is written under the harness's call
    id of A1's call, which the code sets, and the write log names that call."""
    chain.hooks.loop["run_agent"] = Labels(label)
    code = command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)
    assert code == command.EXIT["ok"], _log(chain.folder)[-6:]
    out = next((chain.folder / "loop").glob("*/loop_result.json")).parent
    lines = [x for x in _jsonl(out / "write_log.jsonl") if x.get("source") == "llm"]
    assert [x["slot"] for x in lines] == [f"{TEE}:splits"]
    assert all(x["ref"] == x["call_id"] == "A1-2" and x["ok"] for x in lines)


def test_a26_round_0_writes_each_value_once_and_the_column_step_none_again(chain):
    """Amendment 26, 26.5, item 6 (b) (part P5's second fault): in a run that solves
    with no repair round, each slot whose value round 0 writes is written once, and no
    later part writes one of them again. P5 ran at 5da8789, whose column step wrote
    round 0's values again (its hold 4). This branch has had the column step's own
    writes only since T9 (2eafb5f) and T9-r (a10539a), so the test guards the fault: it
    passes before 26.5's change and after it."""
    code = command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)
    assert code == command.EXIT["ok"], _log(chain.folder)[-6:]
    out = next((chain.folder / "loop").glob("*/loop_result.json")).parent
    lines = _jsonl(out / "write_log.jsonl")
    values = [
        x["slot"]
        for x in lines
        if x["part"] == "round0"
        and x.get("source") != "repair"
        and not str(x.get("by")).startswith("step:")
    ]
    assert values and len(values) == len(set(values))
    again = [
        x["seq"] for x in lines if x["part"] != "round0" and x.get("slot") in values
    ]
    assert again == []


def test_a_tees_split_is_refused_when_the_open_case_lists_its_products_otherwise(chain):
    """B-S1's read-back of a tee's product order (amendment 75, 75.3, item 3): the
    stand-in opens D0's case with the tee's products in the other order than D0's record
    lists them; the stage's door reads that order before the fill's split, refuses the
    split naming both orders, and never writes it."""
    ops = chain.record["structure_operations"]
    (tee,) = [name for name, op in ops.items() if op["type"] == "teeop"]
    seed = chain.fake.seed

    def reversed_products(fake):
        seed(fake)
        fake.units[tee]["ports"]["Products"].reverse()

    chain.fake.seed = reversed_products
    command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)
    out = next((chain.folder / "loop").glob("*/proposals.jsonl")).parent
    order = list(ops[tee]["products"])
    assert len(order) == 2
    offered = [
        x for x in _jsonl(out / "proposals.jsonl") if x.get("slot") == f"{TEE}:splits"
    ]
    assert offered
    for line in offered:
        (problem,) = line["problems"]
        assert str(order[::-1]) in problem and str(order) in problem
    assert "SplitsValue" not in chain.fake.units[tee]["puts"]
    written = [
        x for x in _jsonl(out / "write_log.jsonl") if x.get("member") == "SplitsValue"
    ]
    assert written == []
