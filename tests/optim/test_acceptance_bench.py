"""The bench script of the checker's bench test (``tools/bench/acceptance_bench.py``;
ACCEPTANCE.md, section 6; brief A-S1, intake, task 2, point 5) on a stand-in session.

No HYSYS. The stand-in "case file" is the JSON text of a made-up flowsheet state: opening
it reads the state, the edits change it, ``SaveAs`` writes it, so each saved copy shows
its one edit. The names and values are made up.
"""

from __future__ import annotations

import contextlib
import json
from pathlib import Path

import pytest

from sketch2sim.optim import acceptance as acc
from sketch2sim.optim.hysys.com_facts import load_registry
from tools.bench import acceptance_bench as bench

from . import a_s1_helpers as h
from .fake_hysys import no_real_hysys  # noqa: F401  (the autouse guard)

h.require_cost_engine()  # the bench script's command imports the launcher (D3)

STATE = {
    "operations": {"MIX-1": "mixerop", "HX-2": "heaterop", "COL-1": "distillation", "RCY-A": "recycle", "RCY-B": "recycle"},
    "ignored": {"RCY-A": False, "RCY-B": False},
    "specs": {"COL-1": {"Purity": True, "Recovery": False, "Reflux Ratio": True, "Boilup": False}},
}
D0 = {
    "recycles": {"R2": {"hysys_name": "RCY-B"}, "R1": {"hysys_name": "RCY-A"}},
    "columns": {
        "U-3": {
            "hysys_name": "COL-1",
            "specs": [
                {"name": "Purity", "type": "clmcompfracspec", "component": ["Comp-B"], "draw": "Product"},
                {"name": "Recovery", "type": "clmcomprecoveryspec", "component": ["Comp-B"], "draw": "Product"},
            ],
        }
    },
    "handle_table": {
        "units": {
            "U-3": {"hysys_name": "COL-1", "type": "distillation"},
            "U-2": {"hysys_name": "HX-2", "type": "heaterop"},
            "U-1": {"hysys_name": "MIX-1", "type": "mixerop"},
            # a drum whose vapour leaves and whose liquid feeds the mixer: not at the edge
            "U-1A": {"hysys_name": "FL-1A", "type": "flashtank"},
            "U-0": {"objects": [{"hysys_name": "PFR-a"}, {"hysys_name": "PFR-b"}]},
        }
    },
    "structure_operations": {
        "FL-1A": {"type": "flashtank", "feeds": ["Raw"], "products": ["Vapour-out", "Liquid"]},
        "MIX-1": {"type": "mixerop", "feeds": ["Feed", "Back", "Liquid"], "products": ["Mixed"]},
        "COL-1": {"type": "distillation", "feeds": ["Mixed"], "products": ["Product", "Bottom", "Side"]},
        "HX-2": {"type": "heaterop", "feeds": ["Side"], "products": ["Side-hot"]},
        "RCY-A": {"type": "recycle", "feeds": ["Bottom"], "products": ["Back"]},
        "RCY-B": {"type": "recycle", "feeds": ["Loop-a"], "products": ["Loop-b"]},
    },
}
CLAIM = {"product": {"stream": "Product", "component": "Comp-B"}}


# -- the stand-in session -------------------------------------------------------------------


class Spec:
    def __init__(self, state, column, name):
        self._s, self._c, self._n = state, column, name

    @property
    def IsActive(self):  # noqa: N802
        return self._s["specs"][self._c][self._n]

    @IsActive.setter
    def IsActive(self, value):  # noqa: N802
        self._s["specs"][self._c][self._n] = bool(value)


class Collection:
    def __init__(self, names, item):
        self.Names, self._item = list(names), item

    def Item(self, name):  # noqa: N802
        if name not in self.Names:
            raise KeyError(name)
        return self._item(name)


class Ns:
    def __init__(self, **kw):
        self.__dict__.update(kw)


class Recycle:
    def __init__(self, session, name):
        self._session, self._n = session, name

    @property
    def IsIgnored(self):  # noqa: N802
        return self._session.state["ignored"][self._n]

    @IsIgnored.setter
    def IsIgnored(self, value):  # noqa: N802
        if not self._session.deaf:
            self._session.state["ignored"][self._n] = bool(value)


class Operations:
    def __init__(self, session):
        self._session = session

    def Item(self, name):  # noqa: N802
        state = self._session.state
        if name not in state["operations"]:
            raise KeyError(name)
        if name in state["ignored"]:
            return Recycle(self._session, name)
        if name in state["specs"]:
            specs = state["specs"][name]
            flowsheet = Ns(
                Specifications=Collection(sorted(specs), lambda n: Spec(state, name, n)),
                ActiveSpecifications=Ns(Names=[n for n, on in specs.items() if on]),
            )
            return Ns(ColumnFlowsheet=flowsheet)
        return Ns(name=name)

    def Remove(self, name):  # noqa: N802
        del self._session.state["operations"][name]


class Session:
    """The verified session calls the script uses: open, holding, deadline, save_as,
    close, start, quit; the case answers through the made-up state."""

    def __init__(self, *, deaf=False):
        self.deaf, self.state, self.held = deaf, None, False
        self.opened, self.saved, self.calls = [], [], []
        self.own_pid = 4242

    @property
    def case(self):
        return Ns(Flowsheet=Ns(Operations=Operations(self)), Solver=Ns(IsSolving=False))

    def start(self):
        self.calls.append("start")

    def quit(self):
        self.calls.append("quit")

    def open(self, path):
        self.opened.append(Path(path))
        self.state = json.loads(Path(path).read_text(encoding="utf-8"))

    def close(self):
        self.calls.append("close")
        self.state = None

    @contextlib.contextmanager
    def holding(self):
        self.held = True
        try:
            yield
        finally:
            self.held = False

    @contextlib.contextmanager
    def deadline(self, seconds):
        assert seconds > 0
        yield

    def save_as(self, path):
        assert not self.held, "saved with the solver held"
        self.saved.append(Path(path))
        Path(path).write_text(json.dumps(self.state, sort_keys=True), encoding="utf-8")


def read_operations(session):
    return dict(session.state["operations"])


def base_folder(tmp_path, d0=D0, state=STATE):
    folder = tmp_path / "bench_base"
    folder.mkdir(parents=True)
    (folder / "base.hsc").write_text(json.dumps(state, sort_keys=True), encoding="utf-8")
    (folder / "d0_record.json").write_text(json.dumps(d0), encoding="utf-8")
    (folder / "gate_inputs.json").write_text(json.dumps(CLAIM), encoding="utf-8")
    return folder


def saved_state(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


# -- the rules ------------------------------------------------------------------------------------


def test_the_rules_choose_from_the_base_folders_records():
    choices = bench.choose(D0, CLAIM)
    assert choices["a"].hysys_name == "RCY-A" and choices["a"].line == "B2"
    assert choices["b"].hysys_name == "COL-1" and choices["b"].line == "B4"
    assert choices["b"].detail == {"column_unit_id": "U-3", "purity_spec": "Purity", "record_specs": ["Recovery"]}
    # U-0 is two objects, U-3 the column, MIX-1 feeds the column, FL-1A's liquid feeds the
    # mixer though its vapour leaves (review of a25bf52, should-fix 1): HX-2 is at the edge
    assert choices["c"].hysys_name == "HX-2" and choices["c"].line == "B3"
    assert choices["c"].detail == {
        "unit_id": "U-2", "type": "heaterop", "products": ["Side-hot"],
        "expected_failing_lines": ["B3", "B5"],
    }


def test_the_unit_at_the_edge_that_makes_no_product_stream_goes_first():
    d0 = json.loads(json.dumps(D0))
    ops = d0["structure_operations"]
    ops["COL-1"]["products"] = ["Draw", "Bottom", "Side"]
    ops["HX-2"] = {"type": "coolerop", "feeds": ["Draw"], "products": ["Product"]}  # the product cooler
    d0["handle_table"]["units"]["U-5"] = {"hysys_name": "VLV-5", "type": "valveop"}
    ops["VLV-5"] = {"type": "valveop", "feeds": ["Side"], "products": ["Vent"]}
    choice = bench.choose(d0, CLAIM)["c"]
    assert choice.hysys_name == "VLV-5" and choice.detail["expected_failing_lines"] == ["B3", "B5"]
    del d0["handle_table"]["units"]["U-5"]  # only the product cooler is at the edge: it is taken
    choice = bench.choose(d0, CLAIM)["c"]
    assert choice.hysys_name == "HX-2" and choice.detail["products"] == ["Product"]
    assert choice.detail["expected_failing_lines"] == ["B3", "B4", "B5"]


def test_without_a_unit_at_the_edge_rule_c_finds_nothing():
    d0 = json.loads(json.dumps(D0))
    d0["structure_operations"]["HX-2"]["products"] = ["Feed"]  # it feeds the mixer: no edge
    with pytest.raises(bench.BenchError, match=r"\(c\): the D0 record's handle table has no unit at the edge"):
        bench.choose(d0, CLAIM)
    shared = json.loads(json.dumps(D0))  # heat integration: an energy stream of two units
    shared["structure_operations"]["HX-2"]["energy"] = ["Q-shared"]
    shared["structure_operations"]["COL-1"]["energy"] = ["Q-shared"]
    with pytest.raises(bench.BenchError, match=r"\(c\)"):
        bench.choose(shared, CLAIM)
    shared["structure_operations"]["COL-1"]["energy"] = ["Q-own"]  # its own energy stream only
    assert bench.choose(shared, CLAIM)["c"].hysys_name == "HX-2"
    del d0["structure_operations"]  # no connections in the record: no edge either
    with pytest.raises(bench.BenchError, match=r"\(c\)"):
        bench.choose(d0, CLAIM)


def test_a_rule_that_finds_nothing_is_named():
    d0 = {"recycles": {}, "columns": {**D0["columns"], "U-9": D0["columns"]["U-3"]}, "handle_table": {"units": {}}}
    with pytest.raises(bench.BenchError) as caught:
        bench.choose(d0, CLAIM)
    text = str(caught.value)
    assert "(a): the D0 record lists no Recycle" in text and "(b): the D0 record lists 2 columns" in text
    assert "(c): the D0 record's handle table has no unit" in text


def test_the_purity_spec_is_the_columns_one_on_the_product_component_at_any_draw():
    # the sheet's product may lie after a product cooler: the draw is not tested (review, finding 2)
    claim = {"product": {"stream": "Other", "component": "Comp-B"}}
    assert bench.choose(D0, claim)["b"].detail["purity_spec"] == "Purity"
    two = json.loads(json.dumps(D0))
    two["columns"]["U-3"]["specs"].append({"name": "Bottom Purity", "type": "clmcompfracspec", "component": ["Comp-B"]})
    with pytest.raises(bench.BenchError, match=r"\(b\): 2 purity specifications"):
        bench.choose(two, claim)


# -- the copies -----------------------------------------------------------------------------------


def make(tmp_path, session=None, **kw):
    base = base_folder(tmp_path, **kw)
    session = session or Session()
    record = {}
    bench.make_copies(base, tmp_path / "out", session, edit_s=30.0, record=record,
                      read_operations=read_operations, echo=lambda line: None)
    return base, session, record


def test_each_broken_copy_holds_its_one_edit_and_base_hsc_is_never_opened(tmp_path):
    base, session, record = make(tmp_path)
    out = tmp_path / "out"
    assert session.opened == [out / "work" / f"{k}_fresh.hsc" for k in "abc"]
    assert base / "base.hsc" not in session.opened
    assert session.saved == [out / name for _, _, name in bench.BROKEN]
    a, b, c = (saved_state(out / name) for _, _, name in bench.BROKEN)
    assert a["ignored"] == {"RCY-A": True, "RCY-B": False}
    assert b["specs"]["COL-1"] == {"Purity": False, "Recovery": True, "Reflux Ratio": True, "Boilup": False}
    assert "HX-2" not in c["operations"] and set(c["operations"]) == set(STATE["operations"]) - {"HX-2"}
    # the record: every hash, every edit
    sha = acc.sha256_file(base / "base.hsc")
    assert record["base"]["sha256"] == record["base"]["sha256_after"] == sha
    assert record["copy"]["sha256"] == sha == acc.sha256_file(out / bench.COPY)
    for entry in record["broken"]:
        assert entry["fresh"]["sha256_before"] == entry["fresh"]["sha256_after"] == sha
        assert entry["saved"]["sha256"] == acc.sha256_file(entry["saved"]["path"]) != sha
    edits = {e["key"]: e["edit"] for e in record["broken"]}
    assert edits["a"] == {"member": "IsIgnored", "before": False, "after": True}
    assert edits["b"]["switched_off"] == "Purity" and edits["b"]["switched_on"] == "Recovery"
    assert edits["c"] == {"member": "Operations.Remove", "removed": "HX-2", "type": "heaterop",
                          "operations_before": 5, "operations_after": 4}


def test_without_another_spec_in_the_record_the_first_inactive_live_spec_is_switched_on(tmp_path):
    d0 = json.loads(json.dumps(D0))
    d0["columns"]["U-3"]["specs"] = d0["columns"]["U-3"]["specs"][:1]
    _, _, record = make(tmp_path, d0=d0)
    assert record["broken"][1]["edit"]["switched_on"] == "Boilup"  # sorted live names, inactive


def test_an_edit_that_does_not_read_back_stops_the_copies(tmp_path):
    with pytest.raises(bench.BenchError, match=r"\(a\): RCY-A does not read IsIgnored True"):
        make(tmp_path, session=Session(deaf=True))


def test_the_purity_spec_must_be_active_in_the_copy(tmp_path):
    state = json.loads(json.dumps(STATE))
    state["specs"]["COL-1"]["Purity"] = False
    with pytest.raises(bench.BenchError, match=r"\(b\): the purity specification 'Purity' is not active"):
        make(tmp_path, state=state)


# -- the command under the light gate ---------------------------------------------------------------


def gate(tmp_path):
    protected = []
    for n in (1, 2):
        path = tmp_path / "oracle" / f"oracle_{n}.hsc"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"SYNTHETIC oracle %d" % n)
        protected += ["--protected", str(path)]
    return tmp_path / "logs" / "notes_A" / "HYSYS_IN_USE_A-S1.md", protected


def test_the_command_makes_the_copies_under_the_light_gate(tmp_path, capsys):
    base = base_folder(tmp_path)
    marker, protected = gate(tmp_path)
    sessions = []

    def factory():
        sessions.append(Session())
        return sessions[-1]

    argv = ["copies", "--base", str(base), "--out", str(tmp_path / "out"), "--marker", str(marker),
            "--deadline-min", "30", *protected]
    assert bench.main(argv, session_factory=factory, read_operations=read_operations) == 0
    out = capsys.readouterr().out
    assert "acceptance bench a-s1-acceptance-bench-1; code " in out
    assert "(a) a_recycle_ignored.hsc: recycle RCY-A" in out and "the checker must fail it on B4" in out
    record = json.loads((tmp_path / "out" / bench.RECORD).read_text(encoding="utf-8"))
    assert record["exit"] == 0 and record["light_gate"]["changed"] == []
    assert len(record["light_gate"]["protected_before"]) == 2
    assert set(record["code"]) == {"commit", "loaded_from", "script"} and record["code"]["loaded_from"]
    assert record["code"]["script"] == str(Path(bench.__file__).resolve())
    assert not marker.exists() and sessions[0].calls[0] == "start" and sessions[0].calls[-1] == "quit"


@pytest.mark.parametrize("why", ["foreign marker", "no recycle", "out exists"])
def test_the_command_refuses_before_hysys(tmp_path, capsys, why):
    d0 = {**D0, "recycles": {}} if why == "no recycle" else D0
    base = base_folder(tmp_path, d0=d0)
    marker, protected = gate(tmp_path)
    if why == "foreign marker":
        held = tmp_path / "logs" / "notes_B" / "HYSYS_IN_USE_B-S1.md"
        held.parent.mkdir(parents=True)
        held.write_text("held", encoding="utf-8")
    if why == "out exists":
        (tmp_path / "out").mkdir()
    started = []
    argv = ["copies", "--base", str(base), "--out", str(tmp_path / "out"), "--marker", str(marker),
            "--deadline-min", "30", *protected]
    assert bench.main(argv, session_factory=lambda: started.append(1)) == bench.EXIT_REFUSED
    assert started == [] and not marker.exists()
    assert "refused:" in capsys.readouterr().out


# -- the layout for the checker ------------------------------------------------------------------


def copies_done(tmp_path):
    base, _, record = make(tmp_path)
    record["exit"] = 0
    (tmp_path / "out" / bench.RECORD).write_text(json.dumps(record), encoding="utf-8")
    fork = tmp_path / "fork_files"
    fork.mkdir()
    view = [{"unit_id": uid} for uid in sorted(D0["handle_table"]["units"])]
    for name in bench.FORK_FILES:
        (fork / name).write_text(json.dumps({"units_unit_view": view, "units": {}}), encoding="utf-8")
    return base, fork


def test_the_layout_gives_the_checker_four_bench_run_folders(tmp_path):
    base, fork = copies_done(tmp_path)
    answers = tmp_path / "answers.json"
    answers.write_text("{}", encoding="utf-8")
    record = bench.layout(base, tmp_path / "out", fork, tmp_path / "bench_runs")
    assert set(record["cases"]) == {"copy", "a", "b", "c"}
    for key, name in bench.CASES:
        inputs = acc.find_inputs(tmp_path / "bench_runs" / key, answers, bench=True)
        assert acc.sha256_file(inputs.built) == acc.sha256_file(tmp_path / "out" / name)
        assert inputs.claim.read_bytes() == (base / "gate_inputs.json").read_bytes()
        assert inputs.d0_record.read_bytes() == (base / "d0_record.json").read_bytes()
        assert inputs.write_log is None and inputs.basis_block is None
    assert json.loads((tmp_path / "bench_runs" / bench.LAYOUT).read_text(encoding="utf-8"))["format"] == bench.LAYOUT_FORMAT


@pytest.mark.parametrize(
    "damage", ["into exists", "a copy changed", "copies not done", "deleted unit not in the view"]
)
def test_the_layout_refuses(tmp_path, damage):
    base, fork = copies_done(tmp_path)
    if damage == "into exists":
        (tmp_path / "bench_runs").mkdir()
    if damage == "deleted unit not in the view":  # B3 would not see (c)'s unit missing
        view = [{"unit_id": u} for u in ("U-0", "U-1", "U-3")]
        (fork / "step7_unit_view.json").write_text(json.dumps({"units_unit_view": view}), encoding="utf-8")
    if damage == "a copy changed":
        (tmp_path / "out" / "b_purity_spec_off.hsc").write_text("{}", encoding="utf-8")
    if damage == "copies not done":
        path = tmp_path / "out" / bench.RECORD
        path.write_text(json.dumps({**json.loads(path.read_text(encoding="utf-8")), "exit": 8}), encoding="utf-8")
    with pytest.raises(bench.BenchError):
        bench.layout(base, tmp_path / "out", fork, tmp_path / "bench_runs")


# -- the script itself ------------------------------------------------------------------------------


def test_every_com_step_is_a_verified_registry_member():
    registry = load_registry()
    assert [m for m in bench.EDIT_MEMBERS if not registry.is_verified(*m)] == []


def test_the_script_names_no_case():
    text = Path(bench.__file__).read_text(encoding="utf-8").lower()
    assert "cs4" not in text and "run6" not in text and "run 6" not in text


def test_the_wall_deadline_bounds_every_edit(tmp_path):
    import time

    base = base_folder(tmp_path)
    with pytest.raises(acc.CheckDeadline):
        bench.make_copies(base, tmp_path / "out", Session(), edit_s=30.0, record={},
                          read_operations=read_operations, echo=lambda line: None,
                          deadline_at=time.monotonic() - 1)


def test_the_layout_refuses_a_base_that_is_not_the_one_copied(tmp_path):
    base, fork = copies_done(tmp_path)
    (base / "base.hsc").write_text("{}", encoding="utf-8")
    with pytest.raises(bench.BenchError, match="does not hash to"):
        bench.layout(base, tmp_path / "out", fork, tmp_path / "bench_runs")
