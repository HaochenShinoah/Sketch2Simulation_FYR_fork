"""Stand-in tests of the fold's wiring in stage d0 and stage loop (amendment 20, 20.2.2,
points 4 to 9; 20.10, points 11 and 12 (a); B-S1's note, section H5).

Stage d0 reads the fork's record through the one fold function (``d0_driver.fork_fold``,
which is ``reflux_fold.fold_returns``) before any other check. On a fold it writes
``fork/outputs/fold_<run id>/`` with the folded step 7 and step 9, makes the structure step
on the fork's built case under the hold, in the form probe 33 showed, saves the folded copy
there with the solver free, and gives D0 that copy and the folded files. Stage loop reads the
fork's record through the same function and takes only a D0 record that names the same
fold. The guard: on the gates' fork records nothing is folded, no fold folder is written and
D0 gets the fork's own case and files.

The fork's build is the neutral stand-in of ``test_spec_loop_reflux_fold`` (units Q1, Q2,
...; streams W1, ...; HYSYS names U1, ... and N1, ...). The case is that file's stand-in of
the members the structure step calls, with the solver's ``IsSolving`` and the column
flowsheet's feed names added here. D0 itself is replaced by a recorder; its own tests are
elsewhere. No HYSYS, no model call.
"""

from __future__ import annotations

import contextlib
import dataclasses
import hashlib
import json
import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest

from sketch2sim.optim.completion_run import IR_FILES, D0Timeouts, ForkIR, load_ir
from sketch2sim.optim.hysys import SessionError, StartRefused
from sketch2sim.optim.settings import loader
from sketch2sim.optim.spec_loop import __main__ as command
from sketch2sim.optim.spec_loop import d0_driver as drv
from sketch2sim.optim.spec_loop import reflux_fold as rf
from sketch2sim.optim.spec_loop import stage
from sketch2sim.optim.spec_loop.values_agent import UnitObjects, instances_for

from .standin_fork_build import (
    ManualTimers,
    no_real_hysys,  # noqa: F401 - the autouse guard
)
from .test_spec_loop_reflux_fold import (
    FORK_RECORDS,
    RECORDS,
    StandinCase,
    basis_of,
    record,
    sheet_of,
)

RUN_ID = "20261202T220000Z-f01d00"
CASE = "Case.hsc"
# the names that 20.2.2, point 6, gives: fork/outputs/fold_<run id>/ and fold_record.json
FOLD_PREFIX = "fold_"
FOLD_RECORD = "fold_record.json"
FOLD_DIR = f"{FOLD_PREFIX}{RUN_ID}"


def sha(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# -- the stand-in case and session ------------------------------------------------------------


class _Solver:
    """``Solver``: ``IsSolving`` reads each value of ``solving`` in turn, then False; each
    read is told to ``on_read`` (the session's record of it)."""

    def __init__(self, solving, on_read=None):
        self.solving, self.looks, self.CanSolve = list(solving), 0, True
        self.on_read = on_read

    @property
    def IsSolving(self):
        self.looks += 1
        if self.on_read is not None:
            self.on_read(self)
        return self.solving.pop(0) if self.solving else False


class _ColumnFeeds:
    """The column flowsheet's ``FeedStreams``: ``Item`` as the structure step calls it and
    ``Names`` as the read-back after the release reads it."""

    def __init__(self, case):
        self._case = case

    def Item(self, name):
        self._case.calls.append(f"FeedStreams.Item({name})")
        if name not in self._case.feeds:
            raise OSError(f"FeedStreams.Item({name!r}): E_FAIL")
        return SimpleNamespace(name=name)

    @property
    def Names(self):
        return tuple(self._case.feeds)


class FoldCase(StandinCase):
    """``StandinCase`` (the column U1 with the feeds N1 and N4, the tee U2 with the outlets
    N4 and N5) with a solver and the column flowsheet's feed names."""

    def __init__(self, mode: str = "both", solving=(), on_read=None):
        super().__init__(mode)
        self.Solver = _Solver(solving, on_read)
        self.Flowsheet.Operations.Item("U1").ColumnFlowsheet.FeedStreams = _ColumnFeeds(
            self
        )


class FoldSession:
    """The session's members that stage d0's fold uses. ``open`` opens a new ``FoldCase``;
    ``save_as`` refuses while the solver is held, as the real session does, and writes the
    file when ``save`` is "file"; ``after_release`` changes the case after the release.
    Each call is recorded in ``events``, each deadline's seconds in ``deadlines``; each
    read of ``Solver.IsSolving`` is the event "is_solving", and in ``reads`` whether the
    solver was free then and the seconds of the deadline open around it (None: none)."""

    def __init__(self, mode="both", *, solving=(), save="file", after_release=None):
        self.mode, self.solving, self.save = mode, solving, save
        self.after_release = after_release
        self.on_start = None
        self.case, self.held = None, False
        self.events: list[str] = []
        self.deadlines: list[float] = []
        self.open_deadlines: list[float] = []
        self.reads: list[tuple[bool, float | None]] = []
        self.opened: list[Path] = []
        self.saved: list[Path] = []
        self.own_pid = self.own_started = None

    def _read(self, solver):
        self.events.append("is_solving")
        open_now = self.open_deadlines[-1] if self.open_deadlines else None
        self.reads.append((solver.CanSolve, open_now))

    def start(self):
        self.events.append("start")
        if self.on_start is not None:
            self.on_start()

    def quit(self):
        self.events.append("quit")
        self.case = None

    def open(self, path):
        self.events.append("open")
        self.opened.append(Path(path))
        self.case = FoldCase(self.mode, self.solving, on_read=self._read)
        self.held = False
        return self.case

    def hold(self):
        self.events.append("hold")
        self.case.Solver.CanSolve, self.held = False, True

    def release(self):
        self.events.append("release")
        self.case.Solver.CanSolve, self.held = True, False
        if self.after_release is not None:
            self.after_release(self.case)

    def save_as(self, path):
        self.events.append("save_as")
        if self.held:
            raise SessionError(
                "release the solver before saving (facts file section 13)"
            )
        self.saved.append(Path(path))
        if self.save == "file":
            Path(path).write_bytes(b"the folded copy")

    def close(self):
        self.events.append("close")
        self.case, self.held = None, False

    @contextlib.contextmanager
    def deadline(self, seconds):
        self.deadlines.append(seconds)
        self.open_deadlines.append(seconds)
        try:
            yield
        finally:
            self.open_deadlines.pop()


class Clock:
    """A clock that moves only when the code sleeps."""

    def __init__(self):
        self.now, self.pauses = 0.0, []

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.pauses.append(seconds)
        self.now += seconds


# -- the run folder ---------------------------------------------------------------------------


def fork_run(tmp_path: Path, lines: tuple[str, ...] = (), **options):
    """A run folder whose ``fork/`` holds the fork's build of a stand-in shape, its step 7
    and step 9, and a built case (a placeholder: the stand-in session never reads it)."""
    folder = command.RunFolder(tmp_path / "runs", "r1")
    folder.fork_output_dir.mkdir(parents=True)
    folder.fork_log_dir.mkdir(parents=True)
    spec, build, view, topology = record(folder.fork_output_dir, lines, **options)
    for name, data in zip(IR_FILES, (view, topology)):
        (folder.fork_log_dir / name).write_text(
            json.dumps(data, indent=2) + "\n", encoding="utf-8"
        )
    (folder.fork_output_dir / CASE).write_bytes(b"the fork's built case")
    return folder, spec, build


def copy_record(tmp_path: Path, name: str):
    """A run folder whose ``fork/`` holds a gate's fork record, as it is, and a built case."""
    folder = command.RunFolder(tmp_path / "runs", "r1")
    folder.fork_output_dir.mkdir(parents=True)
    folder.fork_log_dir.mkdir(parents=True)
    source = FORK_RECORDS / name
    shutil.copyfile(source / drv.SCRIPT_NAME, folder.fork_output_dir / drv.SCRIPT_NAME)
    for file in IR_FILES:
        shutil.copyfile(source / file, folder.fork_log_dir / file)
    (folder.fork_output_dir / CASE).write_bytes(b"the fork's built case")
    return folder, json.loads((source / "SOURCE.json").read_text(encoding="utf-8"))


def fork_files(folder) -> dict[str, str]:
    """Every file under ``fork/`` with its SHA-256, the fold folders left out."""
    root = Path(folder.path)
    return {
        p.relative_to(root).as_posix(): sha(p)
        for p in (root / "fork").rglob("*")
        if p.is_file() and not p.parent.name.startswith(FOLD_PREFIX)
    }


def fold_folders(folder) -> list[str]:
    return sorted(
        p.name
        for p in Path(folder.fork_output_dir).iterdir()
        if p.name.startswith(FOLD_PREFIX)
    )


def run_stage_d0(folder, monkeypatch, session, *, sheet=None, basis=None):
    """``stage_d0`` with D0 replaced by a recorder and the basis block given; returns the
    exit code and D0's calls."""
    log = command.Log(Path(folder.path) / "spec_loop_log.jsonl")
    root = Path(folder.path).parent
    gate = command.Gate(root / "HYSYS_IN_USE_T.md", root, {}, log, "")
    watchdog = command.Watchdog(
        600.0,
        folder=folder,
        log=log,
        gate=gate,
        timer=ManualTimers(),
        exit_fn=lambda code: None,
        kill_tree=lambda pid: {"returncode": 0},
    )
    calls: list[dict] = []

    def d0_run(session_, **kwargs):
        calls.append(kwargs)
        return SimpleNamespace(
            outcome="completed", record="d0_record.json", case=None, close=None
        )

    monkeypatch.setattr(command.d0_driver, "run", d0_run)
    monkeypatch.setattr(
        command.d0_driver,
        "load_basis_block",
        lambda path: basis if basis is not None else basis_of([]),
    )
    hooks = command.Hooks(
        fork_build=None,
        session_factory=lambda lg: session,
        process_table=None,
        protected_dir=root,
        timeouts={k: 60.0 for k in command.D0_TIMEOUTS},
    )
    code = command.stage_d0(
        folder,
        sheet if sheet is not None else sheet_of(),
        loader.TEMPLATE_PATH,
        log,
        run_id=RUN_ID,
        hooks=hooks,
        gate=gate,
        watchdog=watchdog,
    )
    return code, calls


def events(folder) -> list[dict]:
    path = Path(folder.path) / "spec_loop_log.jsonl"
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]


def driver_record(folder) -> dict:
    path = Path(folder.path) / f"d0_driver_{RUN_ID}.json"
    return json.loads(path.read_text(encoding="utf-8"))


# -- d0_arguments: the fold first ------------------------------------------------------------


def test_d0_arguments_reads_the_record_through_the_fold_given_the_ir(tmp_path):
    spec, build, view, topology = record(tmp_path)
    sheet, basis = sheet_of(), basis_of([])
    with pytest.raises(drv.DrawnRefluxReturn):  # without the IR: nothing is folded
        drv.d0_arguments(build, sheet, basis=basis, utilities={}, dT_min=10.0)
    arguments = drv.d0_arguments(
        build,
        sheet,
        basis=basis,
        utilities={},
        dT_min=10.0,
        ir=ForkIR(view, topology, {}),
    )
    (fold,) = arguments.fold.folds
    assert (fold.column, fold.returned, fold.tee) == ("Q1", spec["returned"], "Q2")
    # every check ran on the folded build, as on that build given directly
    direct = drv.d0_arguments(
        arguments.fold.build, sheet, basis=basis, utilities={}, dT_min=10.0
    )
    assert arguments.record() == direct.record()
    assert direct.fold is None


def test_d0_arguments_gives_a_record_without_a_return_back_as_it_is(tmp_path):
    spec, build, view, topology = record(tmp_path, returns=0)
    sheet, basis = sheet_of(product="W4"), basis_of([])
    arguments = drv.d0_arguments(
        build,
        sheet,
        basis=basis,
        utilities={},
        dT_min=10.0,
        ir=ForkIR(view, topology, {}),
    )
    assert arguments.fold.folds == () and arguments.fold.not_folded == ()
    assert dataclasses.asdict(arguments.fold.build) == dataclasses.asdict(build)
    direct = drv.d0_arguments(build, sheet, basis=basis, utilities={}, dT_min=10.0)
    assert arguments.record() == direct.record()


def test_fork_fold_is_the_fold_function_with_its_named_stop(tmp_path):
    spec, build, view, topology = record(tmp_path)
    fold = drv.fork_fold(build, None, view, topology)
    expected = rf.fold_returns(view, topology, build)
    assert fold.record() == expected.record()
    assert rf.dump_json(fold.unit_view) == rf.dump_json(expected.unit_view)
    spec, build, view, topology = record(tmp_path, way=("heaterop",))
    with pytest.raises(drv.DrawnRefluxReturn) as stop:
        drv.fork_fold(build, None, view, topology)
    assert stop.value.questions[0]["reason"] == "unit_on_the_way"


# -- stage d0: a named stop writes no fold folder and starts no HYSYS ------------------------

NAMED_STOPS = [
    # the fold's own stop, with its reason (point 3: a heater on the way)
    pytest.param(
        {"way": ("heaterop",)},
        ("drawn_reflux_return", "unit_on_the_way"),
        id="a_return_the_fold_does_not_take",
    ),
    # a check of d0_arguments on the folded record (20.10, point 11)
    pytest.param(
        {"lines": ("add_unit('Q9', 'U9', TYPES['distillation'])",)},
        ("too_many_columns", None),
        id="a_check_after_the_fold",
    ),
]


@pytest.mark.parametrize(("options", "stop"), NAMED_STOPS)
def test_a_named_stop_writes_no_fold_folder_and_starts_no_hysys(
    tmp_path, monkeypatch, options, stop
):
    code, reason = stop
    folder, spec, build = fork_run(tmp_path, **options)
    if "lines" in options:  # the fold does fold this record: the stop comes after it
        view, topology = (
            json.loads((folder.fork_log_dir / n).read_text(encoding="utf-8"))
            for n in IR_FILES
        )
        assert drv.fork_fold(build, sheet_of(), view, topology).folds
    before = fork_files(folder)
    session = FoldSession()
    exit_code, calls = run_stage_d0(folder, monkeypatch, session)
    assert exit_code == command.EXIT["named_stop"]
    assert fold_folders(folder) == [] and fork_files(folder) == before
    assert session.events == [] and calls == []
    assert not (Path(folder.path) / f"d0_driver_{RUN_ID}.json").exists()
    questions = json.loads((Path(folder.path) / "questions.json").read_text("utf-8"))
    assert questions["stop"] == code
    if reason is not None:
        assert questions["questions"][0]["reason"] == reason
    assert [e["event"] for e in events(folder)] == ["named_stop"]


# -- stage d0: the fold on HYSYS --------------------------------------------------------------


def test_stage_d0_folds_on_hysys_and_gives_d0_the_folded_copy(tmp_path, monkeypatch):
    folder, spec, build = fork_run(tmp_path)
    before = fork_files(folder)
    fork_case = folder.fork_output_dir / CASE
    out = folder.fork_output_dir / FOLD_DIR
    session = FoldSession("both")
    at_start = []
    session.on_start = lambda: at_start.append(
        (
            sorted(p.name for p in out.iterdir()),
            json.loads((out / FOLD_RECORD).read_text(encoding="utf-8")),
            driver_record(folder)["fold"],
        )
    )
    exit_code, calls = run_stage_d0(folder, monkeypatch, session)
    assert exit_code == command.EXIT["ok"]
    # before HYSYS started: the folder with the folded step 7 and step 9 and the fold
    # record, the same block as the driver record's, with no structure and no case
    ((listing, fold_at_start, block),) = at_start
    assert listing == sorted([FOLD_RECORD, *IR_FILES])
    assert fold_at_start == block
    assert block["structure"] is None and block["hashes"]["folded"]["case"] is None
    # the structure step: the fork's case opened, held, folded, released, the solver
    # read idle, the copy saved
    assert session.events == [
        "start",
        "open",
        "hold",
        "release",
        "is_solving",
        "save_as",
        "close",
        "quit",
    ]
    assert session.opened == [fork_case] and session.saved == [out / CASE]
    # the fold folder, under the fork case's own name; the fork's files as they were
    assert sorted(p.name for p in out.iterdir()) == sorted(
        [CASE, FOLD_RECORD, *IR_FILES]
    )
    assert fork_files(folder) == before
    assert command.find_build_case(folder) == fork_case
    # D0 gets the folded copy and the folded files with their hashes
    (call,) = calls
    assert call["case_path"] == out / CASE
    assert dict(call["ir"].files) == {n: sha(out / n) for n in IR_FILES}
    assert call["ir"].unit_view == json.loads((out / IR_FILES[0]).read_text("utf-8"))
    assert spec["returned"] not in json.dumps(call["ir"].unit_view)
    assert call["arguments"].fold.folds[0].returned == spec["returned"]
    # the fold record: fold_record.json and the driver record's block are one
    fold = json.loads((out / FOLD_RECORD).read_text(encoding="utf-8"))
    assert driver_record(folder)["fold"] == fold
    assert fold["rule"] == rf.RULE and fold["folder"] == f"fork/outputs/{FOLD_DIR}"
    assert [f["returned"] for f in fold["folds"]] == [spec["returned"]]
    assert fold["folds"][0]["removed"]
    assert fold["hashes"] == {
        "original": {
            "case": sha(fork_case),
            **{n: sha(folder.fork_log_dir / n) for n in IR_FILES},
        },
        "folded": {"case": sha(out / CASE), **{n: sha(out / n) for n in IR_FILES}},
    }
    structure = fold["structure"]
    assert structure["ok"] is True and structure["error"] is None
    assert (structure["source"], structure["case"]) == (CASE, CASE)
    for key in ("opened", "held", "released", "saved", "closed"):
        assert structure[key] is True, key
    assert structure["settle"]["idle"] is True
    # probe 33's form: the tray section's DeleteFeedStream takes the stream too
    assert [(x["made"], x["ok"]) for x in structure["lines"]] == [
        (True, True),
        (False, True),
    ]
    assert structure["lines"][1]["note"] == rf.GONE_BEFORE
    assert structure["checks"] == [{key: True for key in drv.FOLD_CHECKS}]
    assert (drv.FOLD_PREFIX, drv.FOLD_RECORD) == (FOLD_PREFIX, FOLD_RECORD)
    (read,) = structure["read_back"]
    assert read["tee_outlets"] == ["N5"] and "N4" not in read["material_streams"]
    logged = [e["event"] for e in events(folder)]
    for event in ("fold_open", "fold_read_back", "fold_saved", "fold_record"):
        assert event in logged, event
    assert logged.index("fold_record") < logged.index("d0_result")
    first = next(e for e in events(folder) if e["event"] == "d0_arguments")
    assert (first["fold"], first["folds"]) == (f"fork/outputs/{FOLD_DIR}", 1)


def test_a_structure_step_that_reads_back_wrong_is_the_error_exit(
    tmp_path, monkeypatch
):
    folder, spec, build = fork_run(tmp_path)
    before = fork_files(folder)
    out = folder.fork_output_dir / FOLD_DIR
    session = FoldSession("keeps")  # DeleteFeedStream returns and changes nothing
    exit_code, calls = run_stage_d0(folder, monkeypatch, session)
    assert exit_code == command.EXIT["error"] and calls == []
    assert session.events == ["start", "open", "hold", "close", "quit"]
    assert sorted(p.name for p in out.iterdir()) == sorted([FOLD_RECORD, *IR_FILES])
    assert fork_files(folder) == before
    fold = json.loads((out / FOLD_RECORD).read_text(encoding="utf-8"))
    assert driver_record(folder)["fold"] == fold
    structure = fold["structure"]
    assert structure["ok"] is False and structure["saved"] is False
    assert structure["closed"] is True and "structure step" in structure["error"]
    assert [(x["made"], x["ok"]) for x in structure["lines"]] == [(True, False)]
    assert fold["hashes"]["folded"]["case"] is None
    logged = {e["event"]: e for e in events(folder)}
    assert logged["fold_record"]["ok"] is False and "fold_failed" in logged


def test_a_deadline_in_the_structure_step_is_the_session_exit(tmp_path, monkeypatch):
    folder, spec, build = fork_run(tmp_path)
    out = folder.fork_output_dir / FOLD_DIR
    session = FoldSession("deadline")  # DeleteFeedStream raises SessionTimeout
    exit_code, calls = run_stage_d0(folder, monkeypatch, session)
    assert exit_code == command.EXIT["session"] and calls == []
    assert session.events == ["start", "open", "hold", "quit"]
    fold = json.loads((out / FOLD_RECORD).read_text(encoding="utf-8"))
    assert driver_record(folder)["fold"] == fold
    structure = fold["structure"]
    assert structure["ok"] is False and structure["error"].startswith("SessionTimeout")
    (line,) = structure["lines"]
    assert line["error"].startswith("SessionTimeout")
    assert not (out / CASE).exists()
    logged = {e["event"]: e for e in events(folder)}
    assert logged["fold_session_error"]["class"] == "SessionTimeout"


def test_a_refused_start_leaves_the_fold_folder_with_its_record(tmp_path, monkeypatch):
    """A start that fails after the fold folder is written (another HYSYS runs): the
    folder holds its fold record, with no structure, the driver record's block; no case
    is made and D0 does not run."""
    folder, spec, build = fork_run(tmp_path)
    before = fork_files(folder)
    out = folder.fork_output_dir / FOLD_DIR
    session = FoldSession()

    def refuse():
        raise StartRefused("another HYSYS runs on this machine")

    session.on_start = refuse
    exit_code, calls = run_stage_d0(folder, monkeypatch, session)
    assert exit_code == command.EXIT["start_refused"] and calls == []
    assert session.events == ["start", "quit"]
    assert sorted(p.name for p in out.iterdir()) == sorted([FOLD_RECORD, *IR_FILES])
    fold = json.loads((out / FOLD_RECORD).read_text(encoding="utf-8"))
    assert driver_record(folder)["fold"] == fold
    assert fold["structure"] is None and fold["hashes"]["folded"]["case"] is None
    assert fork_files(folder) == before
    assert "start_refused" in [e["event"] for e in events(folder)]


def test_folded_files_that_cannot_be_read_are_the_error_exit(tmp_path, monkeypatch):
    folder, spec, build = fork_run(tmp_path)
    session = FoldSession()

    def unreadable(plan):
        raise OSError("the folded step 7 cannot be read")

    monkeypatch.setattr(command.d0_driver, "folded_ir", unreadable)
    exit_code, calls = run_stage_d0(folder, monkeypatch, session)
    assert exit_code == command.EXIT["error"] and calls == []
    assert session.events[-2:] == ["close", "quit"]
    logged = {e["event"]: e for e in events(folder)}
    assert logged["fold_files_error"]["class"] == "OSError"
    assert logged["fold_record"]["ok"] is True


def test_a_fold_folder_is_written_once(tmp_path):
    folder, spec, build = fork_run(tmp_path)
    ir = load_ir(folder)
    fold = drv.fork_fold(build, None, ir.unit_view, ir.topology)
    (folder.fork_output_dir / FOLD_DIR).mkdir()
    with pytest.raises(FileExistsError):
        drv.prepare_fold(
            folder, RUN_ID, fold, case=folder.fork_output_dir / CASE, ir=ir
        )
    assert list((folder.fork_output_dir / FOLD_DIR).iterdir()) == []


# -- make_fold, part by part ------------------------------------------------------------------


def _plan(tmp_path):
    folder, spec, build = fork_run(tmp_path)
    ir = load_ir(folder)
    fold = drv.fork_fold(build, None, ir.unit_view, ir.topology)
    case = folder.fork_output_dir / CASE
    return drv.prepare_fold(folder, RUN_ID, fold, case=case, ir=ir)


def _timeouts(**values) -> D0Timeouts:
    fields = [f.name for f in dataclasses.fields(D0Timeouts)]
    return D0Timeouts(**{k: float(i + 1) for i, k in enumerate(fields)} | values)


def _make(session, plan, **options):
    logged: list[tuple[str, dict]] = []
    structure = drv.make_fold(
        session,
        plan,
        timeouts=options.pop("timeouts", _timeouts()),
        log=lambda event, data: logged.append((event, data)),
        **options,
    )
    return structure, [event for event, _ in logged]


def test_each_part_of_the_structure_step_has_its_deadline(tmp_path):
    plan = _plan(tmp_path)
    session, timeouts = FoldSession(), _timeouts()
    structure, logged = _make(session, plan, timeouts=timeouts)
    assert structure["ok"] is True
    assert session.deadlines == [
        timeouts.open_s,
        timeouts.structure_s,
        timeouts.structure_release_s,
        timeouts.read_s,
        timeouts.save_s,
        timeouts.close_s,
    ]
    # the wait reads the solver free, under the release's own deadline (D0's
    # release_structure)
    assert session.reads == [(True, timeouts.structure_release_s)]
    assert session.events.index("release") < session.events.index("is_solving")
    assert logged == [
        "fold_open",
        "fold_structure",
        "fold_structure",
        "fold_read_back",
        "fold_saved",
    ]


def test_the_step_waits_for_the_solver_after_the_release(tmp_path):
    plan, clock = _plan(tmp_path), Clock()
    session = FoldSession(solving=(True, True))
    structure, logged = _make(session, plan, clock=clock, sleep=clock.sleep)
    assert structure["ok"] is True
    assert structure["settle"] == {"idle": True, "looks": 3, "seconds": 0.5}
    assert clock.pauses == [drv.FOLD_POLL_S, drv.FOLD_POLL_S]
    # every read after the release and under its deadline; the save after the last
    assert session.reads == [(True, _timeouts().structure_release_s)] * 3
    assert session.events == [
        "open",
        "hold",
        "release",
        "is_solving",
        "is_solving",
        "is_solving",
        "save_as",
        "close",
    ]


def test_a_solver_still_busy_after_the_release_ends_the_step(tmp_path):
    plan, clock = _plan(tmp_path), Clock()
    session = FoldSession(solving=(True,) * 100)
    structure, logged = _make(
        session,
        plan,
        timeouts=_timeouts(structure_release_s=1.0),
        clock=clock,
        sleep=clock.sleep,
    )
    assert structure["ok"] is False and structure["settle"]["idle"] is False
    assert "IsSolving" in structure["error"] and structure["closed"] is True
    assert "save_as" not in session.events and not plan.case.exists()
    assert logged[-1] == "fold_failed"


def test_a_case_that_reads_back_unfolded_after_the_release_is_not_saved(tmp_path):
    plan = _plan(tmp_path)
    session = FoldSession(after_release=lambda case: case.feeds.append("N4"))
    structure, logged = _make(session, plan)
    assert structure["ok"] is False and structure["closed"] is True
    (checks,) = structure["checks"]
    assert checks == {
        "feed_gone_from_column": False,
        "feed_gone_from_column_flowsheet": False,
        "stream_gone": True,
        "tee_keeps_its_onward_outlets": True,
    }
    assert "save_as" not in session.events and logged[-1] == "fold_failed"


def test_a_failed_read_after_the_release_is_recorded_and_fails_its_check(tmp_path):
    plan = _plan(tmp_path)

    def lose_outlets(case):
        case.outlets = None  # AttachedProducts.Names raises

    session = FoldSession(after_release=lose_outlets)
    structure, logged = _make(session, plan)
    (read,), (checks,) = structure["read_back"], structure["checks"]
    assert read["tee_outlets"]["error"].startswith("TypeError")
    assert checks["tee_keeps_its_onward_outlets"] is False
    assert structure["ok"] is False and "save_as" not in session.events


def test_a_save_that_writes_no_file_ends_the_step(tmp_path):
    plan, clock = _plan(tmp_path), Clock()
    session = FoldSession(save="none")
    structure, logged = _make(
        session,
        plan,
        timeouts=_timeouts(save_wait_s=1.0),
        clock=clock,
        sleep=clock.sleep,
    )
    assert structure["ok"] is False and structure["saved"] is False
    assert structure["closed"] is True and "SaveAs.call.4" in structure["error"]
    assert session.events[-2:] == ["save_as", "close"]


@pytest.mark.parametrize(
    ("member", "use"),
    [
        ("IsSolving", "solver.IsSolving (get)"),  # a read of the wait
        ("DeleteFeedStream", "tray_section.DeleteFeedStream (call)"),  # a call
    ],
)
def test_an_unverified_member_refuses_the_step_before_any_call(tmp_path, member, use):
    class Registry:
        def check(self, uses):
            return [f"{k}.{m} ({a}) is not verified" for k, m, a in uses if m == member]

    plan = _plan(tmp_path)
    session = FoldSession()
    structure, logged = _make(session, plan, registry=Registry())
    assert structure["error"] == f"refused before any call: {use} is not verified"
    assert session.events == [] and structure["opened"] is False
    assert logged == ["fold_failed"]


# -- stage loop: the fork's record read through the same fold --------------------------------


def _d0_record(case_path: str, hashes=None) -> dict:
    return {"inputs": {"case_path": case_path, "hashes": dict(hashes or {})}}


def _folded_hashes(fold) -> dict:
    return {
        "unit_view": hashlib.sha256(rf.dump_json(fold.unit_view)).hexdigest(),
        "topology": hashlib.sha256(rf.dump_json(fold.topology)).hexdigest(),
    }


def test_stage_loop_reads_the_folded_record_when_d0_ran_on_the_same_fold(tmp_path):
    folder, spec, build = fork_run(tmp_path)
    ir = load_ir(folder)
    fold = drv.fork_fold(build, None, ir.unit_view, ir.topology)
    d0 = _d0_record(f"fork/outputs/{FOLD_DIR}/{CASE}", _folded_hashes(fold))
    got_build, got_view = stage.fork_record(folder, d0, sheet_of())
    assert dataclasses.asdict(got_build) == dataclasses.asdict(fold.build)
    assert spec["returned"] not in got_build.streams
    assert rf.dump_json(got_view) == rf.dump_json(fold.unit_view)


def _no_fold_in_d0(folder):
    return _d0_record(f"fork/outputs/{CASE}")


def _other_hash(key):
    def make(folder):
        ir = load_ir(folder)
        build = drv.read_fork_build(folder.fork_output_dir / drv.SCRIPT_NAME)
        hashes = _folded_hashes(drv.fork_fold(build, None, ir.unit_view, ir.topology))
        hashes[key] = "0" * 64
        return _d0_record(f"fork/outputs/{FOLD_DIR}/{CASE}", hashes)

    return make


def _without_step9(folder):
    (folder.fork_log_dir / IR_FILES[1]).unlink()
    return _d0_record(f"fork/outputs/{FOLD_DIR}/{CASE}")


DISAGREEMENTS = [
    pytest.param(
        {}, _no_fold_in_d0, "D0 ran on the fork's own case", id="not_folded_in_d0"
    ),
    pytest.param(
        {"returns": 0},
        lambda folder: _d0_record(f"fork/outputs/{FOLD_DIR}/{CASE}"),
        "the fold folds nothing",
        id="nothing_to_fold",
    ),
    pytest.param({}, _other_hash("unit_view"), "unit_view", id="another_step7_hash"),
    pytest.param({}, _other_hash("topology"), "topology", id="another_step9_hash"),
    pytest.param({}, _without_step9, "step 9 is missing", id="no_step9"),
]


@pytest.mark.parametrize(("options", "make", "why"), DISAGREEMENTS)
def test_stage_loop_stops_when_d0_names_another_fold(tmp_path, options, make, why):
    folder, spec, build = fork_run(tmp_path, **options)
    product = "W4" if options.get("returns") == 0 else "W5"
    with pytest.raises(stage.LoopStop) as stop:
        stage.fork_record(folder, make(folder), sheet_of(product=product))
    assert stop.value.code == "fold_disagrees" and why in str(stop.value)
    assert stop.value.questions[0]["id"] == "q_fold"


def test_stage_loop_reads_a_record_without_a_return_as_it_is(tmp_path):
    folder, spec, build = fork_run(tmp_path, returns=0)
    view = json.loads((folder.fork_log_dir / IR_FILES[0]).read_text("utf-8"))
    got_build, got_view = stage.fork_record(
        folder, _no_fold_in_d0(folder), sheet_of(product="W4")
    )
    assert dataclasses.asdict(got_build) == dataclasses.asdict(build)
    assert got_view == view


def test_stage_loop_reads_step_7_as_it_is_without_step_9(tmp_path):
    folder, spec, build = fork_run(tmp_path)
    view = json.loads((folder.fork_log_dir / IR_FILES[0]).read_text("utf-8"))
    (folder.fork_log_dir / IR_FILES[1]).unlink()
    got_build, got_view = stage.fork_record(folder, _no_fold_in_d0(folder), sheet_of())
    assert dataclasses.asdict(got_build) == dataclasses.asdict(build)
    assert got_view == view


def test_stage_loop_stops_on_a_return_the_fold_does_not_take(tmp_path):
    folder, spec, build = fork_run(tmp_path, way=("heaterop",))
    with pytest.raises(drv.DrawnRefluxReturn):
        stage.fork_record(folder, _no_fold_in_d0(folder), sheet_of())


# -- the values agent: a tee left with one outlet gets no split ------------------------------


def test_a_tee_with_one_outlet_gets_no_split_slot():
    def slots(products):
        unit = UnitObjects("U2", "teeop", "Q2", feeds=("N2",), products=products)
        found = instances_for([unit], {}, partial_condenser=False, spec_names={})
        return [i.slot.name for i in found]

    assert slots(("N5",)) == []
    assert slots(("N4", "N5")) == ["splits"]


# -- the guard (20.10, point 12 (a)): the gates' fork records --------------------------------


def _guarded(monkeypatch):
    """d0_arguments in its stand-in form: the fold of the record as the real function
    reads it, no other check (the gates' records are not this file's neutral shapes)."""

    def arguments(build, sheet, *, ir=None, **_):
        fold = drv.fork_fold(build, sheet, ir.unit_view, ir.topology)
        return drv.D0Arguments({}, [], "", {}, {}, fold=fold)

    monkeypatch.setattr(command.d0_driver, "d0_arguments", arguments)


def test_the_guards_stand_in_folds_the_plain_shape(tmp_path, monkeypatch):
    """The control of the guard below: the same stand-in folds a record with a return, so
    a stage d0 that never folds fails the guard too."""
    _guarded(monkeypatch)
    folder, spec, build = fork_run(tmp_path)
    exit_code, calls = run_stage_d0(folder, monkeypatch, FoldSession())
    assert exit_code == command.EXIT["ok"] and fold_folders(folder) == [FOLD_DIR]
    (call,) = calls
    assert call["case_path"] == folder.fork_output_dir / FOLD_DIR / CASE


@pytest.mark.parametrize("name", RECORDS)
def test_the_guard_the_gates_records_go_to_d0_as_they_are(tmp_path, monkeypatch, name):
    _guarded(monkeypatch)
    folder, source = copy_record(tmp_path, name)
    before = fork_files(folder)
    listing = sorted(p.name for p in folder.fork_output_dir.iterdir())
    session = FoldSession()
    exit_code, calls = run_stage_d0(folder, monkeypatch, session)
    assert exit_code == command.EXIT["ok"]
    # no return, no fold folder, no structure step; the fork's files as they were
    assert fold_folders(folder) == []
    assert sorted(p.name for p in folder.fork_output_dir.iterdir()) == listing
    assert fork_files(folder) == before
    assert session.events == ["start", "quit"]
    assert "fold" not in driver_record(folder)
    # D0 gets the fork's own case and the fork's own files, by their hashes; the fold
    # leaves the build, step 7 and step 9 as they are
    (call,) = calls
    assert call["case_path"] == folder.fork_output_dir / CASE
    assert dict(call["ir"].files) == {f: source["files"][f]["sha256"] for f in IR_FILES}
    fold, ir = call["arguments"].fold, load_ir(folder)
    build = drv.read_fork_build(folder.fork_output_dir / drv.SCRIPT_NAME)
    assert fold.folds == () and fold.not_folded == ()
    assert dataclasses.asdict(fold.build) == dataclasses.asdict(build)
    assert rf.dump_json(fold.unit_view) == rf.dump_json(ir.unit_view)
    assert rf.dump_json(fold.topology) == rf.dump_json(ir.topology)
    # stage loop reads the same record as it is
    got_build, got_view = stage.fork_record(folder, _no_fold_in_d0(folder), sheet_of())
    assert dataclasses.asdict(got_build) == dataclasses.asdict(build)
    assert got_view == json.loads(
        (folder.fork_log_dir / IR_FILES[0]).read_text("utf-8")
    )


# -- the floor that stage d0 logs (amendment 24, 24.8, item 2) --------------------------------

FOLD_ENTRIES = (
    "open_s",
    "structure_s",
    "structure_release_s",
    "read_s",
    "save_s",
    "save_wait_s",
    "close_s",
)


def test_the_folds_deadlines_are_seven_entries_of_d0s_table():
    assert drv.FOLD_DEADLINES == FOLD_ENTRIES
    assert drv.fold_floor_s(D0Timeouts(**command.D0_TIMEOUTS)) == 960.0
    assert drv.fold_floor_s(D0Timeouts(**{k: 1.0 for k in command.D0_TIMEOUTS})) == 7.0


def test_stage_d0_logs_its_floor_with_the_folds_deadlines(tmp_path, monkeypatch):
    folder, spec, build = fork_run(tmp_path)
    exit_code, calls = run_stage_d0(folder, monkeypatch, FoldSession("both"))
    assert exit_code == command.EXIT["ok"] and len(calls) == 1  # nothing is refused
    logged = events(folder)
    names = [e["event"] for e in logged]
    floor = next(e for e in logged if e["event"] == "d0_floor")
    timeouts = D0Timeouts(**{k: 60.0 for k in command.D0_TIMEOUTS})  # the stand-in's
    assert floor["fold_s"] == 7 * 60.0
    assert floor["d0_steps_s"] == timeouts.total()
    assert floor["session_s"] == command.SESSION_START_AND_END_S
    assert floor["floor_s"] == (
        timeouts.total() + command.SESSION_START_AND_END_S + 7 * 60.0
    )
    # above the stand-in's wall of 600 s: the line says so, and refuses nothing
    assert floor["wall_left_s"] <= 600.0
    assert "not a forecast" in floor["above_wall"]
    assert names.index("d0_arguments") < names.index("d0_floor")
    assert names.index("d0_floor") < names.index("fold_open")


def test_stage_d0_logs_its_floor_without_a_fold(tmp_path, monkeypatch):
    folder, spec, build = fork_run(tmp_path, returns=0)
    exit_code, calls = run_stage_d0(
        folder, monkeypatch, FoldSession("both"), sheet=sheet_of(product="W4")
    )
    assert exit_code == command.EXIT["ok"] and len(calls) == 1
    assert fold_folders(folder) == []
    floor = next(e for e in events(folder) if e["event"] == "d0_floor")
    timeouts = D0Timeouts(**{k: 60.0 for k in command.D0_TIMEOUTS})
    assert floor["fold_s"] == 0.0
    assert floor["floor_s"] == timeouts.total() + command.SESSION_START_AND_END_S
