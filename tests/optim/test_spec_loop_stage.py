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
            if callable(answer):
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
        if self.split is not None:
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
        if problems and self.split is None:
            return Outcome(
                agent, "A1-2", fallback("rejected_3"), "fallback", "rejected_3", 3
            )
        assert not problems, problems
        return Outcome(agent, "A1-2", value, "llm", None, 1)


def seed_from(record: dict[str, Any]):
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
    return [e for e in _log(chain.folder) if e["event"] == "pass_test"]


def _loop_end(chain) -> dict:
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
    assert result["free_rounds"] == "on" and result["book"] == "closed"
    assert result["rounds"] == 0 and _loop_end(chain)["last_part"] == "open_loop"
    checkpoints = _loop_end(chain)["checkpoints"]
    assert set(checkpoints) == {"d0", "round0", "column", "open_loop"}
    assert all(Path(p).is_file() for p in checkpoints.values())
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
        "answers_unused",
        "call_limit",
        "beds_off_band",
    }
    assert result["beds_off_band"] == {}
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
    (step,) = [json.loads(p.read_text("utf-8")) for p in (out / "steps").iterdir()]
    assert step["step"] == "column" and step["by"] == "rule" and step["ok"]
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
    assert (
        base_reads[f"tray_section|{column_name}/Main Tower|NumberOfTrays|stages"] == 23
    )
    names = [e["event"] for e in _log(chain.folder)]
    assert names.index("save_as") < names.index("export_parts") < names.index("built")
    assert all(key.count("|") == 3 for key in base_reads)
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
    assert not list((chain.folder / "loop").glob("*/work.hsc"))


def test_with_the_agents_off_the_tee_stays_open_and_the_loop_ends_unsolved(chain):
    del chain.hooks.loop["run_agent"]
    code = command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)
    assert code == command.EXIT["unsolved"]
    out = next((chain.folder / "loop").glob("*/loop_result.json")).parent
    result = json.loads((out / "loop_result.json").read_text(encoding="utf-8"))
    assert not result["solved"] and result["calls_used"] == 0
    assert not (out / "built.hsc").exists() and not (out / "export").exists()
    assert result["free_rounds"] == "off"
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


class _Spec:
    def __init__(self, name, active=False):
        self.name, self.IsActive, self.SpecifiedStage = name, active, None


class _StuckSpec(_Spec):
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
    assert column.off_after_prepare == set()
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
    assert stop.value.code == "spec_off_switch"
    assert "Ovhd Vap Rate" in str(stop.value) and "read back differs" in str(stop.value)


def test_the_stage_writes_only_through_the_door(chain):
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
    assert 0 in holds and max(holds) >= 3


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
    own = {"step": "reaction", "result": {"beds": beds, "met": True}, "error": error}
    (steps / f"{n}_reaction.json").write_text(
        json.dumps(
            {"step": "reaction", "n": n, "result": own, "ok": True, "error": error}
        ),
        encoding="utf-8",
    )


def _bed(**values):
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
    _reaction_file(steps, 12, [], error={"class": "refused", "problems": ["x"]})
    (steps / "11_column.json").write_text("{}", encoding="utf-8")
    record = {"structure_operations": {"Bed A": {"feeds": ["In"], "products": ["Out"]}}}
    assert stg.beds_from_steps(tmp_path, record) == [
        {
            "hysys_name": "Bed A",
            "outlet": "Out",
            "area_m2": pytest.approx(math.pi * 0.05**2 / 4.0 * 400),
            "void_fraction": 1.0,
            "volume_m3": 4.25,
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
            proposal("material_stream", "S1", "Temperature.SetValue"),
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
        {"spec": "Reflux Ratio", "line": 9, "target": None},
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
    assert not list((chain.folder / "loop").glob("*/work.hsc"))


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
    case = SimpleNamespace(
        feeds={"Feed Stream": "F-1"}, component_order=["Alpha", "Beta"]
    )
    entry = _composition_entry({"Alpha": 1.0, "Beta": 0.0})
    by_slot = {"F-1:composition": entry, "F-1:temperature": {"id": "t1", "value": 30.0}}
    events = []
    assert stg.feed_compositions(case, by_slot, lambda *e: events.append(e)) == []
    assert by_slot["F-1:composition"] is entry and events == []


def test_a_composition_that_names_a_component_the_case_lacks_stops_the_stage():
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


def test_a_round_0_value_that_does_not_land_starts_a_free_round(chain, monkeypatch):
    from sketch2sim.optim.spec_loop import writer

    real = writer.Door.read_back

    def differs(self, proposal):
        record, ok = real(self, proposal)
        if proposal.slot.endswith(":splits"):
            return record, False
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
    from sketch2sim.optim.spec_loop import writer

    real = writer.Door.write

    def write(self, items, **kw):
        result = real(self, items, **kw)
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
    assert not list((out / "steps").glob("*.json"))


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
    assert [u["id"] for u in result["answers_unused"]] == ["a17", "a20", "a22"]
    assert result["beds_off_band"] == {}


def test_without_case_basis_round_0_is_written_and_read_back_then_it_stops(
    chain, monkeypatch
):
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
    rows, dT_min = _workbook_utilities()
    entry = stg.energy_stream_entry(
        "Q-E-103", FIRED, PROVISIONAL, [90.0], utilities=rows, dT_min=dT_min
    )
    assert entry["hysys_name"] == "Q-E-103" and entry["utility"] == "LP Steam"
    assert "utility_by_temperature" in entry["rule"]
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
    with pytest.raises(stg.d0_driver.NoUtility) as stop:
        stg.energy_stream_entry(
            "Q-E-103", FIRED, PROVISIONAL, [300.0], utilities=no_fire, dT_min=dT_min
        )
    assert stop.value.questions[0]["about"] == "E-103"


def _split_reads_back_different(monkeypatch):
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
    assert builder["params"]["start_pair"] == ["reflux_ratio", "distillate_rate"]
    assert builder["params"]["final_pair"] == ["purity", "distillate_rate"]
    assert builder["params"]["start_goals"] == rule["params"]["start_goals"]
    assert builder["params"]["iteration_cap"] == 1000
    assert rounds[1]["answer"]["params"] == builder["params"]
    lines = _jsonl(out / "write_log.jsonl")
    first, last = builder["write_seq"]
    labels = {
        (x["part"], x["round"], x["by"], x["call_id"])
        for x in lines
        if first <= x["seq"] <= last
    }
    assert labels == {("column", 1, "builder", "builder-3")}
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
    work.write_bytes(first.read_bytes())
    fake.open(str(work))
    assert fake.values[("a stream", "a value")] == 1.0
    assert fake.specs[name]["active"] is True


def test_with_free_rounds_off_the_fixed_menu_runs_with_the_agents_on(
    chain, monkeypatch
):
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
    stg.stop_on_other_order(record)
    with pytest.raises(stg.LoopStop) as stop:
        stg.stop_on_other_order({**record, **change})
    assert stop.value.code == code


def test_a_d0_record_with_a_recycle_stops_before_hysys(chain, monkeypatch):
    monkeypatch.setattr(stg, "_import_step", lambda name: None)
    path = next((chain.folder / "d0").glob("*/d0_record.json"))
    record = json.loads(path.read_text(encoding="utf-8"))
    record["recycles"] = [{"name": "RCY-1"}]
    path.write_text(json.dumps(record), encoding="utf-8")
    code = command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)
    assert code == command.EXIT["named_stop"]
    stop = json.loads((chain.folder / "questions.json").read_text(encoding="utf-8"))
    assert stop["stage"] == "loop" and stop["stop"] == "long_order"
    assert not list((chain.folder / "loop").glob("*/work.hsc"))


def _neutral_build(tmp_path, products, *, units=(), connections=()):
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
    build = _neutral_build(tmp_path, [("W2", "distillate"), ("W3", "bottoms")])
    assert stg.overhead_draw(build, "Q1", _product("N3")) == "bottoms"


def test_a_product_that_leaves_at_the_bottom_through_a_pump_and_a_cooler_is_traced(
    tmp_path,
):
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
    sheet = json.loads((ORACLE2 / "answers.json").read_text(encoding="utf-8"))
    bottoms = "11"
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
    assert start["side"] == "bottom"
    assert start["keys"][1] == sheet["product"]["component"]
    assert start["x_bottoms"] == sheet["product"]["purity"]["value"]
    assert (path.parent / "built.hsc").is_file()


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
EXPECTED_READS = [DUTY, BED, INLET, OUTLET, VENT, SIDE, SIDE_LIGHT]


def _as_claimed(read: dict) -> dict:
    return {"components": None, "note": None, **read}


def _record_with(chain, completion: dict) -> dict:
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
    assert stg.d0_read_terms(record)[5]["components"] is not SIDE["components"]


def test_a_record_with_no_read_terms_gives_an_empty_list():
    assert stg.d0_read_terms({}) == []
    assert stg.d0_read_terms({"completion": None}) == []
    only_structure = {"substitute_units": [{"invariant": [STRUCTURE_ONLY]}]}
    assert stg.d0_read_terms({"completion": only_structure}) == []
    odd = [None, {"invariant": [None, {"read": "S1"}, {"parts": {"a": DUTY}}]}]
    completion = {"substitute_units": {"x": 1}, "add_outlets": odd}
    assert stg.d0_read_terms({"completion": completion}) == []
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
    assert len(places.reads) == len(EXPECTED_READS)
    _, problems = ac.check_claim(export / "gate_inputs.json", places)
    assert problems == []


def test_r_s1s_step_modules_are_imported_by_their_names_written_out():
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
    monkeypatch.setitem(sys.modules, "sketch2sim.optim.recycle_step", None)
    monkeypatch.delattr(optim, "recycle_step", raising=False)
    assert stg._import_step("recycle_step") is None
    assert stg._import_step("no_such_step") is None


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
    reset, save = 200.0, 100.0
    assert bound("P", "free") == 500.0 + save
    assert bound("Q", "free") == reset + save
    assert bound("P", "reset_and_run") == reset + 300.0 + save
    assert bound("Q", "reset_and_run") == reset + save
    assert bound("P", "raise_cap_once") == reset + 300.0 + save
    assert bound("unknown", "free") == reset + save
    assert bound("P", "fixed") == 300.0 + save
    assert bound("Q", "fixed") == save


def round_deadlines_seen(monkeypatch) -> list:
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
    (column,) = chain.record["columns"].values()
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
    assert deadlines.steps == {"round0": both, "column": both, "open_loop": both}


def test_in_the_short_order_open_loop_fails_where_the_purity_goal_is_not_the_sheets(
    chain, monkeypatch
):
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
    end = _loop_end(chain)
    assert end["solved"] is False and end["stop_reason"] == stg.PURITY_INACTIVE_AT_SAVE
    assert result["unsolved"]["purity_spec"] == "Benzene Purity"
    assert "Benzene Purity" not in result["unsolved"]["active_specs"]
    assert not (out / "built.hsc").exists()


def test_the_purity_check_at_the_save_keeps_the_error_of_a_column_it_cannot_read():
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


def test_with_the_agents_off_each_answer_that_fills_no_slot_is_listed_unused(chain):
    del chain.hooks.loop["run_agent"]
    code = command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)
    assert code == command.EXIT["unsolved"]
    out = next((chain.folder / "loop").glob("*/loop_result.json")).parent
    result = json.loads((out / "loop_result.json").read_text(encoding="utf-8"))
    slots = json.loads((out / "slots.json").read_text(encoding="utf-8"))
    assert result["answers_unused"] == [
        {"id": u["id"], "reason": u["reason"]} for u in slots["unmapped"]
    ]
    assert [u["id"] for u in result["answers_unused"]] == ["a17", "a20", "a22"]


class Recite(Harness):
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
    chain.hooks.loop["run_agent"] = Recite()
    code = command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)
    assert code == command.EXIT["ok"], _log(chain.folder)[-6:]
    out = next((chain.folder / "loop").glob("*/loop_result.json")).parent
    result = json.loads((out / "loop_result.json").read_text(encoding="utf-8"))
    assert [u["id"] for u in result["answers_unused"]] == ["a20", "a22"]
    lines = _jsonl(out / "write_log.jsonl")
    assert [x["ok"] for x in lines if x["ref"] == "a17"] == [True]


class Labels(Harness):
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
    chain.hooks.loop["run_agent"] = Labels(label)
    code = command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)
    assert code == command.EXIT["ok"], _log(chain.folder)[-6:]
    out = next((chain.folder / "loop").glob("*/loop_result.json")).parent
    lines = [x for x in _jsonl(out / "write_log.jsonl") if x.get("source") == "llm"]
    assert [x["slot"] for x in lines] == [f"{TEE}:splits"]
    assert all(x["ref"] == x["call_id"] == "A1-2" and x["ok"] for x in lines)


def test_a26_round_0_writes_each_value_once_and_the_column_step_none_again(chain):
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
