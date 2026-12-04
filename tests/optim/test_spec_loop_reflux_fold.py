"""Stand-in tests of ``spec_loop.reflux_fold``: the fold of a drawn reflux return (amendment
20, 20.2.2; helper tasks H5, H7 and H7b; a mixer with one inlet and one outlet on the way,
amendment 24, 24.2, item 8).

The fork's build is a small script written here in the form the fork's template gives it,
with neutral ids (units Q1, Q2, ...; streams W1, W2, ...; HYSYS names U1, ... and N1, ...;
no id names its role), and its ``step7_unit_view.json`` and ``step9_topology.json`` are
worked out from that build. The structure step runs on a stand-in case of the members it
calls, through the spec loop's lookup. The guard runs on the gates' fork records
(``tests/optim/fixtures/fork_records``), read as they are. No HYSYS, no model call.

These are the stand-in tests of 20.2.2, point 12. Each fails where its code is not there:
without the module (as at 5da8789) the file stops at collection, and against a stub of the
module's API that folds nothing every test fails (a test that expects nothing to change
first checks that the same function folds the plain shape, :func:`live`). The tests of two
other streams' code (stage basis, B-S2; ``record_check``, A-S1) are marked to fail while
that code is not in the checkout (the section "point 12's tests of the other pieces").
"""

from __future__ import annotations

import contextlib
import copy
import dataclasses
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from sketch2sim.optim.completion import check_column_units, check_tears, ir_graph
from sketch2sim.optim.hysys import SessionTimeout
from sketch2sim.optim.hysys.com_facts import load_registry
from sketch2sim.optim.spec_loop import d0_driver as drv
from sketch2sim.optim.spec_loop import reflux_fold as rf
from sketch2sim.optim.spec_loop.answers import AnswerSheet
from sketch2sim.optim.spec_loop.status import make_lookup

ROOT = Path(__file__).resolve().parents[2]
FORK_RECORDS = ROOT / "tests" / "optim" / "fixtures" / "fork_records"
RECORDS = sorted(
    p.name for p in FORK_RECORDS.iterdir() if (p / "SOURCE.json").is_file()
)

HEAD = '''"""A stand-in of the fork's generated script (helpers left out)."""
TYPES = {
    "distillation": ["distillation"],
    "teeop": ["teeop"],
    "pumpop": ["pumpop"],
    "valveop": ["valveop"],
    "mixerop": ["mixerop"],
    "heaterop": ["heaterop"],
    "coolerop": ["coolerop"],
    "tankop": ["tankop"],
    "compressor": ["compressor"],
    "expandop": ["expandop"],
}
'''


# -- the stand-in build, its step 7 and step 9 -----------------------------------------------


def shape(
    way: tuple[str, ...] = (),
    after: tuple[str, ...] = (),
    *,
    role: str = "distillate",
    place: dict | None = None,
    onward: int = 1,
    returns: int = 1,
    tee: bool = True,
) -> dict:
    """A column Q1 with its main feed W1 on stage 5 and its products W2 (of ``role``) and
    W3. The tee Q2 (none when ``tee`` is False) has the outlets W4, W5, ...: its first
    ``returns`` go back to Q1 at ``place`` (stage 1 when None), the first of them through
    units of the types ``after``; its other ``onward`` go on. W2 runs into the tee through
    units of the types ``way`` (without a tee, the way's last stream feeds Q1). The units
    of the way and after it are Q3, Q4, ..., their outlets the next free W ids."""
    units = [("Q1", "distillation")] + ([("Q2", "teeop")] if tee else [])
    streams = ["W1", "W2", "W3"]
    connections: list[tuple[str, str, str]] = []
    count = {"unit": 2, "stream": 3}

    def new_stream() -> str:
        count["stream"] += 1
        streams.append(f"W{count['stream']}")
        return streams[-1]

    def run(stream: str, types: tuple[str, ...]) -> str:
        for type_ in types:
            count["unit"] += 1
            unit = f"Q{count['unit']}"
            units.append((unit, type_))
            connections.append((unit, stream, "single_in"))
            stream = new_stream()
            connections.append((unit, stream, "single_out"))
        return stream

    outlets = [new_stream() for _ in range(returns + onward)] if tee else []
    top = run("W2", way)
    if tee:
        connections.append(("Q2", top, "tee_in"))
        connections += [("Q2", s, "tee_out") for s in outlets]
        backs = outlets[:returns]
    else:
        backs = [top]
    feeds = [("Q1", "W1", {"stage": 5})]
    ends = [run(back, after) if i == 0 else back for i, back in enumerate(backs)]
    feeds += [("Q1", end, {"stage": 1} if place is None else place) for end in ends]
    other = "distillate" if role == "bottoms" else "bottoms"
    return {
        "units": units,
        "streams": streams,
        "connections": connections,
        "feeds": feeds,
        "products": [("Q1", "W2", role), ("Q1", "W3", other)],
        "returned": ends[0] if ends else None,
        "onward": outlets[returns:],
    }


def script(spec: dict, lines: tuple[str, ...] = ()) -> str:
    """The generated script of a shape: unit Qn is named Un, stream Wn is named Nn."""
    out = [HEAD]
    out += [f"add_unit({k!r}, {'U' + k[1:]!r}, TYPES[{t!r}])" for k, t in spec["units"]]
    out += [f"add_stream({s!r}, {'N' + s[1:]!r})" for s in spec["streams"]]
    out += [f"connect({u!r}, {s!r}, {r!r})" for u, s, r in spec["connections"]]
    for column, stream, options in spec["feeds"]:
        extra = "".join(f", {k}={v!r}" for k, v in options.items())
        out.append(f"connect_column_feed({column!r}, {stream!r}{extra})")
    out += [
        f"connect_column_product({c!r}, {s!r}, {r!r})" for c, s, r in spec["products"]
    ]
    return "\n".join([*out, *lines]) + "\n"


def ir_of(build: drv.ForkBuild) -> tuple[dict, dict]:
    """``step7_unit_view.json`` and ``step9_topology.json`` of a build, in its order."""
    ends = {s: {"from": None, "to": None} for s in build.streams}
    for unit, stream, role in build.connections:
        ends[stream]["to" if role.endswith("_in") else "from"] = unit
    for column, feeds in build.column_feeds.items():
        for stream in feeds:
            ends[stream]["to"] = column
    for column, products in build.column_products.items():
        for stream in products.values():
            ends[stream]["from"] = column

    def role(stream: str) -> str:
        end = ends[stream]
        if end["from"] is None:
            return "feed"
        return "product" if end["to"] is None else "intermediate"

    view, rows = [], {}
    for key, unit in build.units.items():
        ins = [s for s, e in ends.items() if e["to"] == key]
        outs = [s for s, e in ends.items() if e["from"] == key]
        view.append(
            {
                "unit_id": key,
                "unit_name": unit.name,
                "tags": [key],
                "streams_in": [
                    {
                        "id": s,
                        "name": build.streams[s],
                        "role": role(s),
                        "from_unit": ends[s]["from"],
                        "connect_point": "unknown",
                    }
                    for s in ins
                ],
                "streams_out": [
                    {
                        "id": s,
                        "name": build.streams[s],
                        "role": role(s),
                        "to_unit": ends[s]["to"],
                        "connect_point": "unknown",
                    }
                    for s in outs
                ],
            }
        )
        rows[key] = {
            "name": unit.name,
            "feeds": [build.streams[s] for s in ins],
            "products": [build.streams[s] for s in outs],
        }
    return {"units_unit_view": view}, {
        "units": rows,
        "failed": [],
        "notes": [],
        "energy": [],
    }


def record(tmp_path, lines: tuple[str, ...] = (), **options):
    """A shape's spec, its read build, step 7 and step 9."""
    spec = shape(**options)
    path = tmp_path / drv.SCRIPT_NAME
    path.write_text(script(spec, lines), encoding="utf-8")
    build = drv.read_fork_build(path)
    view, topology = ir_of(build)
    return spec, build, view, topology


def sheet_of(product: str = "W5", answers=(), values=()) -> AnswerSheet:
    """An answer sheet with the product at ``product`` (component Alpha) and the given
    entries under ``answers_to_questions`` (origin ``user_added``) and ``values``."""
    data = {
        "product": {"stream": product, "component": "Alpha"},
        "columns": [],
        "values": list(values),
        "answers_to_questions": [
            {"question": f"q{i}", "answer": entry} for i, entry in enumerate(answers)
        ],
    }
    return AnswerSheet(Path("answers.json"), "0" * 64, data)


def entry(kind: str, label: str, id_: str = "a1") -> dict:
    location = {"kind": kind, "label": label}
    if kind == "stream":
        location["role"] = "internal"
    return {"id": id_, "quantity": "temperature", "location": location, "value": 40.0}


def basis_of(energy: list[str]) -> drv.BasisBlock:
    data = {
        "format": drv.BASIS_FORMAT,
        "package": "Peng-Robinson",
        "block": {
            "property_package": {"to": "Peng-Robinson"},
            "substitute_units": [],
            "energy_streams": [{"unit_id": unit} for unit in energy],
        },
        "required": ["Alpha", "Beta"],
        "columns": {
            "Q1": {
                "stages": 10,
                "feed_stage": 5,
                "hysys_stages": 10,
                "hysys_feed_stage": 5,
                "stages_basis": "trays",
            }
        },
    }
    assert drv.basis_problems(data) == []
    return drv.BasisBlock(Path("basis_block.json"), "bench", "0" * 64, data)


def without(view: dict, topology: dict, build: drv.ForkBuild, key: str):
    """Step 7, step 9 and the build with every trace of the stream ``key`` taken out by
    hand: what a fold that removes only that stream must give."""
    view, topology, build = (
        copy.deepcopy(view),
        copy.deepcopy(topology),
        copy.deepcopy(build),
    )
    name = build.streams.pop(key)
    for unit in view["units_unit_view"]:
        for side in ("streams_in", "streams_out"):
            unit[side] = [s for s in unit[side] if s["id"] != key]
    for row in topology["units"].values():
        for side in ("feeds", "products"):
            row[side] = [n for n in row[side] if n != name]
    build.connections = [c for c in build.connections if c[1] != key]
    for column, feeds in build.column_feeds.items():
        build.column_feeds[column] = [s for s in feeds if s != key]
        build.feed_places.get(column, {}).pop(key, None)
    return view, topology, build


def assert_unchanged(result: rf.FoldResult, view, topology, build) -> None:
    assert rf.dump_json(result.unit_view) == rf.dump_json(view)
    assert rf.dump_json(result.topology) == rf.dump_json(topology)
    assert dataclasses.asdict(result.build) == dataclasses.asdict(build)


def live(tmp_path: Path) -> None:
    """The control of a test that expects nothing to change: the same function folds the
    plain shape (a tee directly after the distillate), so that a function that folds
    nothing fails the test too."""
    folder = tmp_path / "control"
    folder.mkdir()
    spec, build, view, topology = record(folder)
    (fold,) = rf.fold_returns(view, topology, build).folds
    assert fold.returned == spec["returned"]


# -- the folds ------------------------------------------------------------------------------


def test_a_tee_directly_after_the_distillate_is_folded(tmp_path):
    spec, build, view, topology = record(tmp_path)
    result = rf.fold_returns(view, topology, build)
    assert result.not_folded == ()
    (fold,) = result.folds
    assert (fold.column, fold.product, fold.role, fold.via, fold.tee) == (
        "Q1",
        "W2",
        "distillate",
        (),
        "Q2",
    )
    assert (fold.returned, fold.stage, fold.onward) == ("W4", 1, ("W5",))
    assert fold.one_outlet_tee is True
    assert fold.hysys == {
        "column": "U1",
        "tray_section": "Main Tower",
        "tee": "U2",
        "returned": "N4",
        "onward": ["N5"],
    }
    # only the returned stream goes: the tee stays, nothing is re-pointed or renamed
    expected = without(view, topology, build, "W4")
    assert_unchanged(result, *expected)
    assert result.build.units == build.units
    assert result.build.outlets("Q2") == ["W5"]
    assert result.build.column_feeds == {"Q1": ["W1"]}
    assert drv.reflux_returns(result.build) == []
    assert result.cycles == {"before": [["Q1", "Q2"]], "after": []}
    folded = result.record()["folds"][0]
    assert folded["split"] == rf.NO_SPLIT and "no open slot" in folded["split"]
    assert folded["removed"]["step7"] == [
        {"unit": "Q2", "list": "streams_out", "id": "W4"},
        {"unit": "Q1", "list": "streams_in", "id": "W4"},
    ]
    assert folded["removed"]["build"]["feed_places"] == [
        {"column": "Q1", "stream": "W4", "place": {"stage": 1, "position": None}}
    ]


@pytest.mark.parametrize("type_", ["pumpop", "valveop"])
def test_a_pump_or_a_valve_before_the_tee_is_folded(tmp_path, type_):
    spec, build, view, topology = record(tmp_path, way=(type_,))
    result = rf.fold_returns(view, topology, build)
    assert result.not_folded == ()
    (fold,) = result.folds
    assert fold.via == (("Q3", type_),) and fold.tee == "Q2"
    assert (fold.product, fold.returned, fold.onward) == ("W2", "W4", ("W5",))
    assert fold.names["Q3"] == "U3" and fold.names["W6"] == "N6"
    assert_unchanged(result, *without(view, topology, build, "W4"))
    assert result.record()["folds"][0]["via"] == [{"unit": "Q3", "type": type_}]
    assert result.cycles == {"before": [["Q1", "Q3", "Q2"]], "after": []}


def test_a_tee_with_two_onward_outlets_keeps_its_split(tmp_path):
    spec, build, view, topology = record(tmp_path, onward=2)
    (fold,) = rf.fold_returns(view, topology, build).folds
    assert fold.onward == ("W5", "W6") and fold.one_outlet_tee is False
    assert fold.record()["split"] == rf.SPLIT_OF_ONWARD


@pytest.mark.parametrize("way", [(), ("pumpop",), ("valveop",)])
def test_p1_and_the_tear_check_pass_on_the_folded_ir_with_no_tear(tmp_path, way):
    spec, build, view, topology = record(tmp_path, way=way)
    types = {key: unit.type for key, unit in build.units.items()}
    before = ir_graph(view)
    assert check_tears(before, []).uncut  # the drawn loop has no tear
    # P1 lets a loop through a valve pass (valveop is not one of its loop types)
    assert check_column_units(before, types).passed is (way == ("valveop",))
    result = rf.fold_returns(view, topology, build)
    after = ir_graph(result.unit_view)
    assert check_column_units(after, types).passed is True
    tears = check_tears(after, [])
    assert tears.cycles == () and tears.uncut == ()


@pytest.mark.parametrize("way", [(), ("pumpop",)])
def test_an_answer_on_the_onward_stream_still_fills_its_slot(tmp_path, way):
    spec, build, view, topology = record(tmp_path, way=way)
    sheet = sheet_of(product="W5")
    basis = basis_of([k for k, t in spec["units"] if t == "pumpop"])
    with pytest.raises(drv.DrawnRefluxReturn):
        drv.d0_arguments(build, sheet, basis=basis, utilities={}, dT_min=10.0)
    result = rf.fold_returns(view, topology, build, sheet=sheet)
    assert drv.match_stream(result.build, "W5") == "W5"
    arguments = drv.d0_arguments(
        result.build, sheet, basis=basis, utilities={}, dT_min=10.0
    )
    specs = arguments.columns["Q1"]["specs"]
    assert [s["draw"] for s in specs] == ["N2", "N2"]
    assert result.sheet_entries == ()


def test_the_same_input_gives_the_same_bytes_and_the_input_stays(tmp_path):
    spec, build, view, topology = record(
        tmp_path,
        way=("pumpop",),
        lines=('units["Q2"].SplitsValue = (0.5, 0.5)',),
    )
    kept = (copy.deepcopy(view), copy.deepcopy(topology), copy.deepcopy(build))
    first = rf.fold_returns(view, topology, build)
    second = rf.fold_returns(view, topology, build)
    assert len(first.folds) == 1 and len(first.dropped_writes) == 1
    for part in ("unit_view", "topology"):
        assert rf.dump_json(getattr(first, part)) == rf.dump_json(getattr(second, part))
    assert rf.dump_json(first.record()) == rf.dump_json(second.record())
    assert (view, topology) == kept[:2]
    assert dataclasses.asdict(build) == dataclasses.asdict(kept[2])
    raw = rf.dump_json(first.unit_view)
    assert raw.endswith(b"}\n") and raw == (
        json.dumps(first.unit_view, indent=2, ensure_ascii=False) + "\n"
    ).encode("utf-8")


def test_a_write_on_the_returned_stream_or_the_split_is_dropped(tmp_path):
    lines = (
        'streams["W4"].Temperature.SetValue(40.0, "C")',
        'flowsheet.MaterialStreams.Item("N4").Pressure.SetValue(1.0, "bar")',
        'units["Q2"].SplitsValue = (0.5, 0.5)',
        'streams["W1"].Temperature.SetValue(30.0, "C")',
    )
    spec, build, view, topology = record(tmp_path, lines=lines)
    assert len(build.writes) == 4
    result = rf.fold_returns(view, topology, build)
    assert [w["line"] for w in result.dropped_writes] == [
        w["line"] for w in build.writes[:3]
    ]
    assert all(
        w["origin"] == "fork_build" and w["reason"] for w in result.dropped_writes
    )
    assert "point 14" in result.dropped_writes[2]["reason"]
    assert "code" not in result.dropped_writes[0]
    assert result.build.writes == build.writes[3:]


def test_a_sheet_entry_on_the_returned_stream_is_recorded(tmp_path):
    spec, build, view, topology = record(tmp_path)
    sheet = sheet_of(product="W4", values=[entry("stream", "N4", "v1")])
    result = rf.fold_returns(view, topology, build, sheet=sheet)
    assert len(result.folds) == 1
    assert [(e["where"], e["id"]) for e in result.sheet_entries] == [
        ("values[0]", "v1"),
        ("product.stream", None),
    ]
    assert all(e["names"] == "W4" and e["became"] for e in result.sheet_entries)


# -- the named stops ------------------------------------------------------------------------

STOPS = [
    pytest.param("overhead_vapour", {"role": "overhead_vapour"}, id="overhead_vapour"),
    pytest.param("unit_after_tee", {"after": ("pumpop",)}, id="unit_after_tee"),
    pytest.param("unit_on_the_way", {"way": ("coolerop",)}, id="unit_on_the_way"),
    pytest.param(
        "unit_on_the_way", {"way": ("pumpop", "heaterop")}, id="unit_on_the_way_2"
    ),
    # point 3: "a cooler, a heater, a vessel, a compressor, any other"
    pytest.param("unit_on_the_way", {"way": ("heaterop",)}, id="unit_on_the_way_3"),
    pytest.param("unit_on_the_way", {"way": ("tankop",)}, id="unit_on_the_way_4"),
    pytest.param("unit_on_the_way", {"way": ("compressor",)}, id="unit_on_the_way_5"),
    pytest.param("unit_on_the_way", {"way": ("expandop",)}, id="unit_on_the_way_6"),
    pytest.param(
        "enters_by_position", {"place": {"position": "top"}}, id="enters_by_position"
    ),
    pytest.param(
        "enters_by_position",
        {"place": {"stage": 1, "position": "top"}},
        id="enters_by_position_stage_1",
    ),
    pytest.param("not_stage_1", {"place": {"stage": 2}}, id="not_stage_1"),
    pytest.param("not_stage_1", {"place": {}}, id="not_stage_1_no_place"),
    pytest.param("no_onward_outlet", {"onward": 0}, id="no_onward_outlet"),
    pytest.param("two_returns_one_tee", {"returns": 2}, id="two_returns_one_tee"),
]


@pytest.mark.parametrize(("reason", "options"), STOPS)
def test_each_named_stop_folds_nothing(tmp_path, reason, options):
    spec, build, view, topology = record(tmp_path, **options)
    result = rf.fold_returns(view, topology, build)
    assert result.folds == () and result.dropped_writes == ()
    count = options.get("returns", 1)
    assert [(n.code, n.reason) for n in result.not_folded] == [
        (rf.REFLUX_CODE, reason)
    ] * count
    assert_unchanged(result, view, topology, build)
    assert result.cycles == {}  # no fold record on a stop (R38)
    with pytest.raises(drv.DrawnRefluxReturn) as stop:
        result.stop()
    assert stop.value.code == "drawn_reflux_return"
    question = stop.value.questions[0]
    assert question["id"] == f"q_reflux_return_Q1_{spec['returned']}"
    assert (question["column"], question["returned"], question["reason"]) == (
        "Q1",
        spec["returned"],
        reason,
    )
    assert len(stop.value.questions) == count


def test_the_question_names_the_units_on_the_way(tmp_path):
    spec, build, view, topology = record(tmp_path, way=("pumpop", "coolerop"))
    (item,) = rf.fold_returns(view, topology, build).not_folded
    assert item.question["units"] == [{"unit": "Q4", "type": "coolerop"}]
    assert item.question["via"] == [
        {"unit": "Q3", "type": "pumpop"},
        {"unit": "Q4", "type": "coolerop"},
    ]


def test_two_returns_of_one_tee_name_each_other(tmp_path):
    spec, build, view, topology = record(tmp_path, returns=2)
    first, second = rf.fold_returns(view, topology, build).not_folded
    assert (first.returned, second.returned) == ("W4", "W5")
    assert first.question["other_returns"] == ["W5"]
    assert second.question["other_returns"] == ["W4"]


@pytest.mark.parametrize(
    "answer",
    [entry("stream", "W4"), entry("stream", "N4"), entry("unit", "Q2")],
    ids=["stream_key", "stream_name", "tee_split"],
)
def test_a_user_added_answer_on_the_return_or_the_split_is_a_stop(tmp_path, answer):
    spec, build, view, topology = record(tmp_path)
    result = rf.fold_returns(view, topology, build, sheet=sheet_of(answers=[answer]))
    (item,) = result.not_folded
    assert (item.code, item.reason) == (rf.REFLUX_CODE, "user_added_answer")
    assert item.question["entries"][0]["where"] == "answers_to_questions[0]"
    assert_unchanged(result, view, topology, build)


def test_an_answer_elsewhere_on_the_sheet_is_no_stop(tmp_path):
    spec, build, view, topology = record(tmp_path)
    sheet = sheet_of(answers=[entry("stream", "W5"), entry("unit", "Q1", "a2")])
    assert len(rf.fold_returns(view, topology, build, sheet=sheet).folds) == 1


def _drop_step9_feed(view, topology):
    topology["units"]["Q1"]["feeds"].remove("N4")


def _rename_step7(view, topology):
    for unit in view["units_unit_view"]:
        for side in ("streams_in", "streams_out"):
            for stream in unit[side]:
                if stream["id"] == "W4":
                    stream["id"] = "W40"


def _step9_name(view, topology):
    del topology["units"]["Q2"]["name"]


@pytest.mark.parametrize(
    "edit",
    [_drop_step9_feed, _rename_step7, _step9_name],
    ids=["step9_feed_missing", "step7_other_id", "step9_unit_unnamed"],
)
def test_a_record_that_disagrees_with_the_build_is_a_stop(tmp_path, edit):
    spec, build, view, topology = record(tmp_path)
    edit(view, topology)
    result = rf.fold_returns(view, topology, build)
    (item,) = result.not_folded
    assert (item.code, item.reason) == (rf.REFLUX_CODE, "not_in_ir")
    assert item.question["problems"]
    assert_unchanged(result, view, topology, build)


def test_a_skipped_connection_of_the_return_is_a_stop(tmp_path):
    spec, build, view, topology = record(
        tmp_path, lines=('skip("Q1", "W4", "not attached")',)
    )
    (item,) = rf.fold_returns(view, topology, build).not_folded
    assert item.reason == "not_in_ir"


@pytest.mark.parametrize(
    "options",
    [
        {"role": "bottoms"},
        {"role": "bottoms", "tee": False, "way": ("heaterop",)},
        {"role": "bottoms", "way": ("heaterop",)},
        {"role": "bottoms", "way": ("pumpop",), "place": {"stage": 10}},
    ],
    ids=["tee", "heater", "heater_and_tee", "pump_and_tee"],
)
def test_a_return_from_the_bottoms_is_a_boilup_stop(tmp_path, options):
    spec, build, view, topology = record(tmp_path, **options)
    result = rf.fold_returns(view, topology, build)
    (item,) = result.not_folded
    assert (item.code, item.reason) == ("drawn_boilup_return", "bottoms_loop")
    assert result.folds == ()
    assert_unchanged(result, view, topology, build)
    with pytest.raises(rf.DrawnBoilupReturn) as stop:
        result.stop()
    assert stop.value.code == "drawn_boilup_return"
    assert isinstance(stop.value, drv.D0DriverStop)
    assert stop.value.questions[0]["id"] == f"q_boilup_return_Q1_{spec['returned']}"


BOTTOM_TEE = (
    'add_unit("Q9", "U9", TYPES["teeop"])',
    'add_stream("W20", "N20")',
    'add_stream("W21", "N21")',
    'connect("Q9", "W3", "tee_in")',
    'connect("Q9", "W20", "tee_out")',
    'connect("Q9", "W21", "tee_out")',
    'connect_column_feed("Q1", "W20", stage=10)',
)


@pytest.mark.parametrize("place", [None, {"stage": 2}], ids=["folds", "stops"])
def test_the_boilup_stop_comes_first(tmp_path, place):
    spec, build, view, topology = record(tmp_path, place=place, lines=BOTTOM_TEE)
    result = rf.fold_returns(view, topology, build)
    codes = [item.code for item in result.not_folded]
    if place is None:
        assert len(result.folds) == 1 and codes == ["drawn_boilup_return"]
    else:
        assert codes == ["drawn_boilup_return", "drawn_reflux_return"]
    with pytest.raises(rf.DrawnBoilupReturn) as stop:
        result.stop()
    assert len(stop.value.questions) == len(codes)


@pytest.mark.parametrize(
    "options",
    [
        {"tee": False, "way": ("pumpop",)},
        {"role": "bottoms", "tee": False, "way": ("pumpop",)},
        {"role": "side_draw"},
    ],
    ids=["top_without_tee", "bottoms_without_tee_or_heater", "side_draw"],
)
def test_a_way_that_is_no_return_is_left_to_the_driver(tmp_path, options):
    live(tmp_path)
    spec, build, view, topology = record(tmp_path, **options)
    result = rf.fold_returns(view, topology, build)
    assert result.folds == () and result.not_folded == ()
    assert_unchanged(result, view, topology, build)
    result.stop()  # nothing to stop: the driver's own checks decide (two_column_feeds)


ALL_SHAPES = [
    {},
    {"way": ("pumpop",)},
    {"way": ("valveop",)},
    {"onward": 2},
    *[p.values[1] for p in STOPS],
    {"role": "bottoms"},
    {"tee": False, "way": ("pumpop",)},
    {"role": "side_draw"},
]


@pytest.mark.parametrize("options", ALL_SHAPES)
def test_every_return_that_todays_detection_finds_is_folded_or_stopped(
    tmp_path, options
):
    # on a shape where today's detection finds nothing, the loop below is empty
    live(tmp_path)
    spec, build, view, topology = record(tmp_path, **options)
    result = rf.fold_returns(view, topology, build)
    taken = {(f.column, f.returned) for f in result.folds} | {
        (n.column, n.returned) for n in result.not_folded if n.code == rf.REFLUX_CODE
    }
    for found in drv.reflux_returns(build):
        assert (found.column, found.returned) in taken


# -- amendment 24, 24.2: a mixer with one inlet and one outlet on the way (item 8) ----------


def mixer_record(tmp_path, inlets: int = 1):
    """The pattern of amendment 24, 24.2, fact 1, in neutral ids: the distillate W2 runs
    through the mixer Q3 (outlet W6) into the tee Q2, whose outlet W4 returns to Q1 on
    stage 1 while W5 goes on. The mixer is connected by the roles that the fork's template
    gives a mixer (``multi_in``, ``mixer_out``); with ``inlets`` 2, a feed of the flowsheet,
    W7, enters it as well."""
    spec = shape(way=("mixerop",))
    roles = {"single_in": "multi_in", "single_out": "mixer_out"}
    spec["connections"] = [
        (unit, stream, roles[role] if unit == "Q3" else role)
        for unit, stream, role in spec["connections"]
    ]
    for _ in range(inlets - 1):
        spec["streams"].append(f"W{len(spec['streams']) + 1}")
        spec["connections"].append(("Q3", spec["streams"][-1], "multi_in"))
    path = tmp_path / drv.SCRIPT_NAME
    path.write_text(script(spec), encoding="utf-8")
    build = drv.read_fork_build(path)
    view, topology = ir_of(build)
    return spec, build, view, topology


def test_a_mixer_with_one_inlet_and_one_outlet_before_the_tee_is_folded(tmp_path):
    """24.2, items 4 and 8 (i): the distillate, a mixer with one inlet and one outlet, a
    tee, the return to stage 1 and an onward stream fold as with a pump or a valve. The
    fold record names the mixer among the units on the way, with its type, under the
    rule's version 2. Only the returned stream goes: the mixer and the tee stay."""
    spec, build, view, topology = mixer_record(tmp_path)
    assert (build.inlets("Q3"), build.outlets("Q3")) == (["W2"], ["W6"])
    result = rf.fold_returns(view, topology, build)
    assert result.not_folded == ()
    (fold,) = result.folds
    assert (fold.column, fold.product, fold.role, fold.via, fold.tee) == (
        "Q1",
        "W2",
        "distillate",
        (("Q3", "mixerop"),),
        "Q2",
    )
    assert (fold.returned, fold.stage, fold.onward) == ("W4", 1, ("W5",))
    assert fold.names["Q3"] == "U3" and fold.names["W6"] == "N6"
    assert_unchanged(result, *without(view, topology, build, "W4"))
    assert result.build.units == build.units
    assert result.cycles == {"before": [["Q1", "Q3", "Q2"]], "after": []}
    folded = result.record()
    assert folded["rule"] == {"id": "reflux_fold", "version": 2}
    assert folded["folds"][0]["via"] == [{"unit": "Q3", "type": "mixerop"}]


def test_p1_the_tear_check_and_d0_pass_once_the_mixers_way_is_folded(tmp_path):
    """24.2, item 8 (i), on stage d0's path. Before the fold, the drawn loop through the
    mixer fails P1 (a mixer is one of its loop types), has no tear, and the driver's own
    check stops it. After the fold, P1 and the tear check pass and D0's arguments are made,
    with the onward stream as the sheet's product."""
    spec, build, view, topology = mixer_record(tmp_path)
    types = {key: unit.type for key, unit in build.units.items()}
    before = ir_graph(view)
    assert check_column_units(before, types).passed is False
    assert check_tears(before, []).uncut
    sheet = sheet_of(product="W5")
    basis = basis_of([])
    with pytest.raises(drv.DrawnRefluxReturn):
        drv.d0_arguments(build, sheet, basis=basis, utilities={}, dT_min=10.0)
    result = rf.fold_returns(view, topology, build, sheet=sheet)
    after = ir_graph(result.unit_view)
    assert check_column_units(after, types).passed is True
    tears = check_tears(after, [])
    assert tears.cycles == () and tears.uncut == ()
    arguments = drv.d0_arguments(
        result.build, sheet, basis=basis, utilities={}, dT_min=10.0
    )
    assert [s["draw"] for s in arguments.columns["Q1"]["specs"]] == ["N2", "N2"]


def test_a_mixer_with_a_second_inlet_on_the_way_is_not_folded(tmp_path):
    """24.2, items 5 and 8 (ii): something is mixed in, so nothing folds and the case stays
    a named stop. The fold's trace asks one inlet of every unit of a way (fact 3), so it
    finds no return through this mixer: the fold changes nothing and gives no stop of its
    own, and the driver's check of the column's feeds stops with ``two_column_feeds``, as
    before the fold. Item 8 (ii) names the stop ``unit_on_the_way``; this trace does not
    give it."""
    live(tmp_path)
    spec, build, view, topology = mixer_record(tmp_path, inlets=2)
    assert (build.inlets("Q3"), build.outlets("Q3")) == (["W2", "W7"], ["W6"])
    result = rf.fold_returns(view, topology, build)
    assert result.folds == () and result.not_folded == ()
    assert_unchanged(result, view, topology, build)
    assert drv.reflux_returns(build) == []
    result.stop()  # the fold gives no stop of its own
    with pytest.raises(drv.TwoColumnFeeds) as stop:
        drv.d0_arguments(
            result.build,
            sheet_of(product="W5"),
            basis=basis_of([]),
            utilities={},
            dT_min=10.0,
        )
    assert stop.value.questions[0]["feeds"] == ["N1", "N4"]


def test_the_stop_of_a_unit_on_the_way_reads_as_24_2_item_4_says(tmp_path):
    """24.2, items 4 and 8: the stop's text names the pump, the valve and the mixer with
    one inlet and one outlet, and the question asks about the same rule."""
    spec, build, view, topology = record(tmp_path, way=("coolerop",))
    (item,) = rf.fold_returns(view, topology, build).not_folded
    assert item.reason == "unit_on_the_way"
    assert item.question["why"].endswith(
        ": a unit that is not a pump, a valve or a mixer with one inlet and one outlet"
        " lies between the column and the tee"
    )
    assert "mixers with one inlet and one outlet" in item.question["asked"]


# -- the guard: the gates' fork records -----------------------------------------------------


def test_the_gates_have_fork_records(tmp_path):
    live(tmp_path)
    assert len(RECORDS) >= 3


@pytest.mark.parametrize("name", RECORDS)
def test_the_fork_records_of_the_gates_are_given_back_unchanged(tmp_path, name):
    live(tmp_path)
    folder = FORK_RECORDS / name
    source = json.loads((folder / "SOURCE.json").read_text(encoding="utf-8"))
    listing = sorted(p.name for p in folder.iterdir())
    build = drv.read_fork_build(folder / drv.SCRIPT_NAME)
    view = json.loads((folder / "step7_unit_view.json").read_bytes().decode("utf-8"))
    topology = json.loads((folder / "step9_topology.json").read_bytes().decode("utf-8"))
    kept = copy.deepcopy(build)
    result = rf.fold_returns(view, topology, build)
    assert result.folds == () and result.not_folded == ()
    assert result.dropped_writes == () and result.sheet_entries == ()
    assert_unchanged(result, view, topology, kept)
    assert result.cycles["before"] == result.cycles["after"]
    assert rf.structure_calls(result) == []
    # no file is written or changed: the folder holds what its source names, as it was
    assert sorted(p.name for p in folder.iterdir()) == listing
    for file, item in source["files"].items():
        digest = hashlib.sha256((folder / file).read_bytes()).hexdigest()
        assert digest == item["sha256"]


# -- the structure step ---------------------------------------------------------------------


class ComFailure(Exception):
    """A stand-in of a COM error."""


class _Names:
    def __init__(self, read):
        self._read = read

    @property
    def Names(self):
        return tuple(self._read())


class _Items:
    def __init__(self, items: dict):
        self._items = items

    def Item(self, name):
        if name not in self._items:
            raise ComFailure(f"Item({name!r}): E_FAIL")
        return self._items[name]


class _Streams:
    def __init__(self, case):
        self._case = case

    @property
    def Names(self):
        self._case.calls.append("MaterialStreams.Names")
        return tuple(self._case.streams)

    def Remove(self, name):
        self._case.calls.append(f"MaterialStreams.Remove({name})")
        if name not in self._case.streams:
            raise ComFailure(f"Remove({name!r}): E_FAIL")
        self._case.drop_stream(name)


class _FeedStreams:
    def __init__(self, case):
        self._case = case

    @property
    def Names(self):
        self._case.calls.append("FeedStreams.Names")
        return tuple(self._case.feeds)

    def Item(self, name):
        self._case.calls.append(f"FeedStreams.Item({name})")
        if name not in self._case.feeds:
            raise ComFailure(f"FeedStreams.Item({name!r}): E_FAIL")
        return SimpleNamespace(name=name)


class _TraySection:
    def __init__(self, case):
        self._case = case

    def DeleteFeedStream(self, feed):
        case = self._case
        case.calls.append(f"DeleteFeedStream({feed.name})")
        if case.mode == "fails":
            raise ComFailure("DeleteFeedStream: E_FAIL")
        if case.mode == "deadline":
            raise SessionTimeout("the call outlasted its deadline")
        if case.mode == "keeps":
            return
        case.feeds.remove(feed.name)
        if case.mode == "both":
            case.drop_stream(feed.name)

    @property
    def FeedStages(self):
        return _Names(lambda: [self._case.stages[f] for f in self._case.feeds])


class StandinCase:
    """The members of the structure step on a case with the column U1 (its feeds N1 on
    stage 5 and N4 on stage 1) and the tee U2 (its outlets N4 and N5). ``mode``: "both"
    (the tray section's DeleteFeedStream takes the exported main stream too, as the
    registry says), "feed" (it takes the feed only), "keeps" (it returns and changes
    nothing), "fails" (it raises a COM error), "deadline" (it raises SessionTimeout). Its
    solver reads idle (``Solver.IsSolving``: the wait after the release in stage d0)."""

    def __init__(self, mode: str = "both"):
        self.mode = mode
        self.Solver = SimpleNamespace(IsSolving=False)
        self.calls: list[str] = []
        self.streams = ["N1", "N2", "N3", "N4", "N5"]
        self.feeds = ["N1", "N4"]
        self.stages = {"N1": "5__Main Tower", "N4": "1__Main Tower"}
        self.outlets = ["N4", "N5"]
        column = SimpleNamespace(
            ColumnFlowsheet=SimpleNamespace(
                FeedStreams=_FeedStreams(self),
                Operations=_Items({"Main Tower": _TraySection(self)}),
            ),
            AttachedFeeds=_Names(lambda: self.feeds),
        )
        tee = SimpleNamespace(AttachedProducts=_Names(lambda: self.outlets))
        self.Flowsheet = SimpleNamespace(
            MaterialStreams=_Streams(self),
            Operations=_Items({"U1": column, "U2": tee}),
        )

    def drop_stream(self, name: str) -> None:
        self.streams.remove(name)
        for side in (self.feeds, self.outlets):
            if name in side:
                side.remove(name)


def _folded(tmp_path) -> rf.FoldResult:
    spec, build, view, topology = record(tmp_path)
    return rf.fold_returns(view, topology, build)


def _apply(case: StandinCase, calls, **options):
    logged: list[tuple[str, dict]] = []

    def log(event, line):
        logged.append((event, copy.deepcopy(line)))

    lookup = make_lookup(SimpleNamespace(case=case))
    lines = rf.apply_structure(case, calls, lookup=lookup, log=log, **options)
    assert [event for event, _ in logged] == ["fold_structure"] * len(lines)
    assert [line for _, line in logged] == lines
    return lines


def test_the_structure_calls_use_verified_members_only(tmp_path):
    calls = rf.structure_calls(_folded(tmp_path))
    assert [(c["object_kind"], c["object"], c["member"]) for c in calls] == [
        ("tray_section", "U1/Main Tower", "DeleteFeedStream"),
        ("flowsheet", "", "MaterialStreams.Remove"),
    ]
    assert calls[0]["args"] == [
        {
            "object_kind": "column_flowsheet",
            "object": "U1",
            "member": "FeedStreams.Item",
            "access": "get",
            "args": ["N4"],
        }
    ]
    assert calls[1]["args"] == ["N4"]
    registry = load_registry()
    for call in calls:
        uses = [(call["object_kind"], call["member"], call["access"])]
        uses += [
            (a["object_kind"], a["member"], a["access"])
            for a in call["args"]
            if isinstance(a, dict)
        ]
        assert registry.check([*uses, *rf.READS[call["member"]]]) == []


def test_the_structure_step_when_the_delete_takes_the_stream_too(tmp_path):
    case = StandinCase("both")
    lines = _apply(case, rf.structure_calls(_folded(tmp_path)))
    assert [(line["made"], line["ok"]) for line in lines] == [
        (True, True),
        (False, True),
    ]
    assert lines[0]["read_back"] == {
        "attached_feeds": ["N1"],
        "feed_stages": ["5__Main Tower"],
    }
    assert lines[1]["note"] == rf.GONE_BEFORE
    assert lines[1]["read_back"]["tee_outlets"] == ["N5"]
    assert "N4" not in lines[1]["read_back"]["material_streams"]
    assert not any(call.startswith("MaterialStreams.Remove") for call in case.calls)
    assert case.feeds == ["N1"] and case.outlets == ["N5"]


def test_the_structure_step_when_the_stream_stays_after_the_delete(tmp_path):
    case = StandinCase("feed")
    lines = _apply(case, rf.structure_calls(_folded(tmp_path)))
    assert [(line["made"], line["ok"]) for line in lines] == [
        (True, True),
        (True, True),
    ]
    assert "MaterialStreams.Remove(N4)" in case.calls
    assert lines[1]["read_back"]["material_streams_before"] == [
        "N1",
        "N2",
        "N3",
        "N4",
        "N5",
    ]
    assert case.streams == ["N1", "N2", "N3", "N5"] and case.outlets == ["N5"]


@pytest.mark.parametrize("mode", ["fails", "keeps"])
def test_a_call_that_fails_or_reads_back_wrong_ends_the_step(tmp_path, mode):
    case = StandinCase(mode)
    lines = _apply(case, rf.structure_calls(_folded(tmp_path)))
    assert len(lines) == 1 and lines[0]["ok"] is False and lines[0]["error"]
    assert lines[0]["made"] is (mode == "keeps")
    assert not any(call.startswith("MaterialStreams") for call in case.calls)


def test_an_unverified_member_is_refused_before_any_call(tmp_path):
    class Registry:
        def check(self, uses):
            return [
                f"{k}.{m} ({a}) is not verified" for k, m, a in uses if "Remove" in m
            ]

    case = StandinCase("both")
    lines = _apply(case, rf.structure_calls(_folded(tmp_path)), registry=Registry())
    assert [line["made"] for line in lines] == [False, False]
    assert lines[0]["error"].startswith("not made")
    assert lines[1]["error"].startswith("refused before any call")
    assert case.calls == []


def test_a_call_outside_the_step_is_refused_before_any_call(tmp_path):
    calls = rf.structure_calls(_folded(tmp_path))
    calls[1] = {**calls[1], "member": "MaterialStreams.Add"}
    case = StandinCase("both")
    lines = _apply(case, calls)
    assert lines[1]["error"].startswith("refused before any call")
    assert case.calls == []


def test_a_deadline_is_raised_again_after_its_line(tmp_path):
    case = StandinCase("deadline")
    logged = []
    lookup = make_lookup(SimpleNamespace(case=case))
    with pytest.raises(SessionTimeout) as error:
        rf.apply_structure(
            case,
            rf.structure_calls(_folded(tmp_path)),
            lookup=lookup,
            log=lambda event, line: logged.append(line),
        )
    (line,) = error.value.fold_structure
    assert line["error"].startswith("SessionTimeout") and logged == [line]
    assert case.calls == ["FeedStreams.Item(N4)", "DeleteFeedStream(N4)"]


# -- point 12's tests of the other pieces (stage basis, record_check) ------------------------
#
# Point 12 also names two tests of code that other streams write: "stage basis asks no
# tear" (B-S2, point 11) and "record_check reproduces the fold and refuses a fold record
# that removes anything else" (A-S1, point 10). Each test below calls that code through its
# public functions, on a fork record of this file's neutral shapes. It is marked to fail
# while the code is not in the checkout, found by a line of its source that its request
# fixes; the mark is strict, so a pass without that line fails too. Once the code is there
# the mark falls away and the test must pass. The third piece of point 12's guard, "no fold
# folder is written", is stage d0's (B-S1's wiring, with its own guard test): the fold
# function writes no file at all (the guard above).


def _source_holds(module: str, text: str) -> bool:
    """True when ``module`` is in the checkout and its source holds ``text`` (read as
    text: the module is not imported)."""
    try:
        found = importlib.util.find_spec(module)
    except ImportError:
        return False
    if found is None or not found.origin or not found.origin.endswith(".py"):
        return False
    return text in Path(found.origin).read_text(encoding="utf-8")


BASIS = "sketch2sim.optim.agents.basis_agent"
RECORD_CHECK = "sketch2sim.optim.record_check"
BASIS_FOLDS = _source_holds(BASIS, '"fold_returns"')
"""Stage basis reads the fork record through B-S1's one fold function (point 11)."""
CHECK_FOLDS = _source_holds(RECORD_CHECK, "fold not reproduced")
"""record_check's link 3 knows the fold (point 10, (iii): the line "fold not reproduced")."""

RUN_ID = "20261202T000000Z-a1b2c3"


def fork_run(run: Path, **options):
    """A run folder's ``fork/`` for a shape, where stage basis and record_check read it:
    the build script in ``fork/outputs``, step 7 and step 9 in ``fork/logs``."""
    outputs, logs = run / "fork" / "outputs", run / "fork" / "logs"
    outputs.mkdir(parents=True)
    logs.mkdir(parents=True)
    spec, build, view, topology = record(outputs, **options)
    (logs / "step7_unit_view.json").write_bytes(rf.dump_json(view))
    (logs / "step9_topology.json").write_bytes(rf.dump_json(topology))
    return spec, build, view, topology


@pytest.mark.xfail(
    not BASIS_FOLDS,
    reason="stage basis through the fold (B-S2; 20.2.2, point 11) is not in this checkout",
    strict=True,
)
@pytest.mark.parametrize("way", [(), ("pumpop",)])
def test_stage_basis_asks_no_tear_for_a_folded_return(tmp_path, way):
    basis = importlib.import_module(BASIS)
    run = tmp_path / "run"
    spec, build, view, topology = fork_run(run, way=way)
    seam = basis.load_seam()
    copied = basis.Copied(package=None, stages=None, feed_stage=None)
    # without the fold, the drawn loop is a cycle of the record, and a tear is asked
    unfolded = basis.load_fork_record(run, dataclasses.replace(seam, fold=None))
    assert unfolded.cycles and basis.asks_for(unfolded, copied, "Q1").tears is True
    # through the fold: the returned stream is gone, no cycle is left, no tear is asked
    folded = basis.load_fork_record(run, seam)
    assert folded.folded == (spec["returned"],) and folded.fold_stops == ()
    assert spec["returned"] not in folded.graph.streams
    assert folded.cycles == ()
    assert basis.asks_for(folded, copied, "Q1").tears is False


IR_NAMES = ("step7_unit_view.json", "step9_topology.json")
CASE = "U1.hsc"
"""The file name of the fork's built case; the folded copy keeps it."""


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class StandinSession:
    """The session's members that stage d0's structure step (``d0_driver.make_fold``) uses,
    around a :class:`StandinCase`: ``open`` gives the case, ``save_as`` writes the copy's
    file (and refuses while the solver is held, as the session does), ``close`` drops the
    case. Its deadlines time nothing."""

    def __init__(self, case: StandinCase):
        self._standin = case
        self.case: StandinCase | None = None
        self.held = False

    def open(self, path):
        self.case = self._standin
        return self.case

    def hold(self):
        self.held = True

    def release(self):
        self.held = False

    def save_as(self, path):
        if self.held:
            raise AssertionError("SaveAs with the solver held")
        Path(path).write_bytes(b"a stand-in of the folded copy of the fork's case")

    def close(self):
        self.case = None

    @contextlib.contextmanager
    def deadline(self, seconds):
        yield


FOLD_TIMEOUTS = SimpleNamespace(
    open_s=1.0,
    structure_s=1.0,
    structure_release_s=1.0,
    read_s=1.0,
    save_s=1.0,
    save_wait_s=1.0,
    close_s=1.0,
)
"""D0's deadlines of the kinds the structure step takes; the stand-in session times
nothing, and the wait for the saved file ends at its first look."""


def chain_run(tmp_path: Path, edit=None) -> Path:
    """A chain run folder after stage d0 folded a tee directly after the distillate, written
    as stage d0 writes it (B-S1's ``dd9d194``; ``B-S1.md`` section H5, "The wiring"),
    through its own functions:

    - ``d0_driver.prepare_fold`` writes ``fork/outputs/fold_<run id>/`` with the folded
      step 7 and step 9;
    - ``make_fold`` makes the structure step on a :class:`StandinSession` and saves the
      folded copy under the fork case's own file name;
    - ``write_fold_record`` writes ``fold_record.json``, whose ``structure`` is the step's
      mapping. The same block is the block ``fold`` of ``d0_driver_<run id>.json``.

    ``d0/<run id>/d0_record.json`` holds what D0 records of its inputs
    (``completion_run.input_hashes``): ``case_path``, the folded copy's path relative to
    the run folder in POSIX form, and the hashes of the copy and of the folded files
    (``folded_ir``). The fork's own files stay as the fork wrote them. ``edit`` changes the
    folded step 7 before it is written; every hash follows it."""
    run = tmp_path / "chain"
    spec, build, view, topology = fork_run(run)
    outputs, logs = run / "fork" / "outputs", run / "fork" / "logs"
    case = outputs / CASE
    case.write_bytes(b"a stand-in of the fork's built case")
    result = rf.fold_returns(view, topology, build)
    if edit is not None:
        folded_view = copy.deepcopy(result.unit_view)
        edit(folded_view)
        result = dataclasses.replace(result, unit_view=folded_view)
    plan = drv.prepare_fold(
        SimpleNamespace(path=run, fork_output_dir=outputs),
        RUN_ID,
        result,
        case=case,
        ir=SimpleNamespace(files={name: _sha(logs / name) for name in IR_NAMES}),
    )
    standin = StandinCase()
    structure = drv.make_fold(
        StandinSession(standin),
        plan,
        timeouts=FOLD_TIMEOUTS,
        log=lambda event, line: None,
        lookup=make_lookup(SimpleNamespace(case=standin)),
    )
    block = drv.write_fold_record(plan, structure)
    folded = drv.folded_ir(plan)
    inputs = {
        "case_path": plan.case.relative_to(run).as_posix(),
        "hashes": {
            "case": _sha(plan.case),
            "unit_view": folded.files["step7_unit_view.json"],
            "topology": folded.files["step9_topology.json"],
        },
    }
    d0 = run / "d0" / RUN_ID
    d0.mkdir(parents=True)
    (d0 / "d0_record.json").write_bytes(rf.dump_json({"inputs": inputs}))
    (run / f"d0_driver_{RUN_ID}.json").write_bytes(rf.dump_json({"fold": block}))
    return run


STRUCTURE_KEYS = {
    "source",
    "case",
    "opened",
    "held",
    "lines",
    "released",
    "settle",
    "read_back",
    "checks",
    "saved",
    "closed",
    "ok",
    "error",
}
"""The keys of the fold record's ``structure`` once stage d0 has made the structure step
(``d0_driver.make_fold``; B-S1's message of 2 Dec, 22:46 UTC). Before HYSYS starts, the
value is null."""


def test_the_chain_folder_is_what_stage_d0_writes(tmp_path):
    # not marked: the folder that record_check is tested on must match stage d0's records
    run = chain_run(tmp_path)
    outputs = run / "fork" / "outputs"
    folder = outputs / f"fold_{RUN_ID}"
    block = json.loads((folder / "fold_record.json").read_text(encoding="utf-8"))
    driver = json.loads((run / f"d0_driver_{RUN_ID}.json").read_text(encoding="utf-8"))
    assert driver["fold"] == block
    assert block["folder"] == f"fork/outputs/fold_{RUN_ID}"
    assert [f["returned"] for f in block["folds"]] == ["W4"]
    structure = block["structure"]
    assert isinstance(structure, dict) and set(structure) == STRUCTURE_KEYS
    assert structure["ok"] is True and structure["error"] is None
    assert structure["saved"] is True and structure["closed"] is True
    assert structure["source"] == structure["case"] == CASE
    lines = structure["lines"]
    assert len(lines) == 2 and all(line["ok"] for line in lines)
    assert structure["checks"] == [dict.fromkeys(drv.FOLD_CHECKS, True)]
    # D0's case_path: relative to the run folder, POSIX, the fork case's own file name
    d0_record = run / "d0" / RUN_ID / "d0_record.json"
    inputs = json.loads(d0_record.read_text(encoding="utf-8"))["inputs"]
    assert inputs["case_path"] == f"fork/outputs/fold_{RUN_ID}/{CASE}"
    folded = block["hashes"]["folded"]
    assert _sha(run / inputs["case_path"]) == inputs["hashes"]["case"] == folded["case"]
    for key, name in (("unit_view", IR_NAMES[0]), ("topology", IR_NAMES[1])):
        assert inputs["hashes"][key] == folded[name] == _sha(folder / name)
    assert block["hashes"]["original"] == {
        "case": _sha(outputs / CASE),
        **{name: _sha(run / "fork" / "logs" / name) for name in IR_NAMES},
    }


def link3(run: Path):
    """record_check's chain links on the folder (no launcher run, no git), and its link 3."""
    check = importlib.import_module(RECORD_CHECK)
    links = check.chain_links(
        SimpleNamespace(launchers=[]), check.ChainRun(run), lambda args: (1, "")
    )
    (line,) = [entry for entry in links if entry.get("link") == 3]
    return check, links, line


def _take_the_onward_stream_too(view: dict) -> None:
    """A folded step 7 that also takes the onward stream W5 out of the tee."""
    for unit in view["units_unit_view"]:
        if unit["unit_id"] == "Q2":
            unit["streams_out"] = [s for s in unit["streams_out"] if s["id"] != "W5"]


ABSENT_LINK = "record_check's link 3 with the fold (A-S1; 20.2.2, point 10) is not in this checkout"


@pytest.mark.xfail(not CHECK_FOLDS, reason=ABSENT_LINK, strict=True)
def test_record_check_reproduces_the_fold(tmp_path):
    check, links, line = link3(chain_run(tmp_path))
    assert line["status"] == check.PASS, line["details"]
    assert "fold: 1 return(s) folded" in json.dumps(links, default=str)


@pytest.mark.xfail(not CHECK_FOLDS, reason=ABSENT_LINK, strict=True)
def test_record_check_refuses_a_fold_that_removes_anything_else(tmp_path):
    check, links, line = link3(chain_run(tmp_path, edit=_take_the_onward_stream_too))
    assert line["status"] == check.FAIL
    assert any("fold not reproduced" in str(d) for d in line["details"])
