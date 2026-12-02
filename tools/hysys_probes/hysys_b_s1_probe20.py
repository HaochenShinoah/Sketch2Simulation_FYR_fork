"""Probe 20 (stream B-S1): COM members that a new flowsheet's units need, on a copy of run 6.

Brief B-S1, step 3 (docs/optimization/sprint/briefs/BRIEF_B-S1_spec_loop.md). It runs on
a copy of run 6's base.hsc in ``runs/new_probe20/<run_id>/work.hsc`` and never opens,
copies to or saves on a protected oracle case. Each part has its own deadline, is
logged before and after, and records every COM call (its value, or its error with the
HRESULT and the inner scode) as one JSON line in
``tools/hysys_probes/results/probe20_<stamp>.jsonl``. Each alternative member is tried
on a unit of its own, written in one hold with the unit's feed, so that no record of a
member depends on an Erase or on a value calculated before it (review of 2 December):

(a) valve: ``Operations.Add(name, "valveop")`` three times, each with a new feed of known
    T, P, flow and composition and a new product stream: the outlet pressure on the
    product stream; the valve's ``PressureDrop.SetValue``; its ``PressureDropValue`` put;
    each product's IsKnown, T and P after the release;
(b) heater duty: two heaters with energy streams: ``energy_stream.HeatFlow.SetValue``;
    ``heater.DutyValue`` put; the outlet temperature after the release;
(c) pump and compressor outlet: two pumps and two compressors: the product stream's
    ``Pressure.SetValue``; the unit's ``ProductPressureValue`` put;
(d) T-101's starting specifications on the copy: the reflux ratio and the distillate
    rate (goals read live from the converged copy, used only when above zero) made
    active in place of the two specifications D0 binds (types ``clmcompfracspec`` and
    ``clmcomprecoveryspec``), every other active specification (run 6's partial
    condenser keeps its condenser temperature) left on; cap 1000; ``DegreesOfFreedom``
    after the release, ``Run``, ``CfsConverged``, ``RefluxRatio``; then switched back
    and run again;
(e) molecular weight and normal boiling point: reads on a stream and on the fluid
    package's components; a name works only when it reads a finite number that is not
    -32767;
(f) an unsolved signal: a valve whose outlet is left unspecified; the product's IsKnown
    and the -32767 value after the release;
(g) the conversion-reactor reads of the plan are optional and not made: run 6 has no
    conversion reactor, and adding one is not a read.

The light gate (RULES.md section 5; brief section 5) is checked by the script: the
protected oracle cases' SHA-256 before and after (hashed, never opened), no other
``HYSYS_IN_USE_*.md`` in the marker's folder, the marker written and removed, the base's
SHA-256 before the copy, a deadline on every part and every release, and a hard wall
deadline (30 minutes by default): a watchdog that, when it fires, kills only the
session's own HYSYS (its PID and start time, never a process whose start is still
pending), hashes the protected cases, writes ``probe20_gate.json``, removes the marker
when no own HYSYS remains, and ends the probe. The parts end a reserve before it, for
the Close and the Quit. HYSYS starts only through ``HysysSession``, whose start check of
decision 16 must pass. Every kill is logged. The probe writes nothing into the run-6
folder and saves no case; it closes the case unsaved before it quits.

Run (from the checkout that holds this script; the run folder, the base and the
protected cases are found in the main checkout; the marker's path is absolute):

    .venv\\Scripts\\python.exe tools\\hysys_probes\\hysys_b_s1_probe20.py --marker C:\\work\\Sketch2Simulation_FYR_fork\\logs\\notes_B\\HYSYS_IN_USE_B-S1.md --account <account>

The values the probe writes are its own round test numbers; it reads T-101's start
pair from the copy itself. Frozen once it has run: a fix is a new probe file.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import os
import secrets
import shutil
import subprocess
import sys
import threading
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:  # run as a script from any folder
    sys.path.insert(0, str(ROOT))

from sketch2sim.optim.hysys.processes import census  # noqa: E402
from sketch2sim.optim.hysys.session import (  # noqa: E402
    HysysSession,
    SessionError,
    SessionTimeout,
    StartRefused,
)

PROBE = "P20"
STREAM = "B-S1"
RUN6 = Path("runs/m1_cs4/d1/20261130T202437Z-d2037d/base.hsc")
RUN6_SHA256 = "7eeda86b51312ef9641214b42dc6c658af2a8d6c21d7183d8a838638616dc7f7"
PROTECTED = {
    "probe11_cs4_oracle.hsc": "e53fc107678c3ff87753acf06b2b65ff5dd0d1a6f9244fba43337fb9245b2b60",
    "probe16_cs4_oracle.hsc": "9d5ee289261abe28edbc5327f8cddb3e477fe4bc6bd982b27445c8744636d048",
}
COLUMN = "T-101 Benzene Column"
D0_SPEC_TYPES = ("clmcompfracspec", "clmcomprecoveryspec")
WALL_DEADLINE_MIN = 30.0
QUIT_RESERVE_S = (
    240.0  # the Close (60 s) and the Quit (90 s and its kill wait) before the wall
)
RESTART_NEEDS_S = (
    300.0 + 120.0 + 60.0
)  # start, reopen and the component read of a restart
RELEASE_S = 120.0
SETTLE_POLL_S = 0.25
COLUMN_RUN_S = 120.0
COLUMN_CAP = 1000
UNKNOWN = -32767.0
PART_DEADLINE_S = {
    "a": 300.0,
    "b": 200.0,
    "c": 400.0,
    "d": 420.0,
    "e": 90.0,
    "f": 120.0,
}
PARTS = ("a", "b", "c", "d", "e", "f")
MIN_PART_S = 30.0
MAX_RESTARTS = 1

# The probe's own round test values (no number of a case).
LIQUID = {"Benzene": 0.5, "Toluene": 0.5}
GAS = {"Hydrogen": 0.5, "Methane": 0.5}
FEED_FLOW_KGMOLE_H = 100.0

EXIT_OK, EXIT_GATE, EXIT_START, EXIT_SESSION, EXIT_HASH_AFTER, EXIT_WALL = (
    0,
    2,
    3,
    4,
    5,
    6,
)


class GateRefused(RuntimeError):
    """A check of the light gate failed; HYSYS was not started."""


class ProtectedPath(GateRefused):
    """A path the probe would open, copy to or save names a protected oracle case."""


# -- files, hashes and the gate -----------------------------------------------------------


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def is_protected(path: Path) -> bool:
    """A path under any ``tools/hysys_probes/results`` folder whose name ends in
    ``_oracle.hsc`` (case-insensitive), or one of the named protected cases."""
    full = Path(path).resolve()
    name = full.name.lower()
    parts = [p.lower() for p in full.parts]
    under_results = any(
        parts[i : i + 3] == ["tools", "hysys_probes", "results"]
        for i in range(len(parts))
    )
    return (under_results and name.endswith("_oracle.hsc")) or name in PROTECTED


def refuse_protected(path: Path, what: str) -> Path:
    if is_protected(path):
        raise ProtectedPath(
            f"{what}: {path} is a protected oracle case; work on a copy"
        )
    return Path(path)


def main_checkout(root: Path = ROOT) -> Path:
    """The main checkout of the repository (where runs/ and logs/ live), found through
    git's common directory; the script's own checkout when git cannot tell."""
    try:
        out = subprocess.run(
            [
                "git",
                "-C",
                str(root),
                "rev-parse",
                "--path-format=absolute",
                "--git-common-dir",
            ],
            capture_output=True,
            text=True,
            timeout=30,
            check=True,
        ).stdout.strip()
        return Path(out).resolve().parent
    except (OSError, subprocess.SubprocessError):
        return root


def protected_hashes(
    folder: Path, expected: Mapping[str, str]
) -> dict[str, str | None]:
    return {
        name: (sha256_file(folder / name) if (folder / name).is_file() else None)
        for name in expected
    }


def utc() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def new_run_id() -> str:
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return f"{stamp}-{secrets.token_hex(3)}"


# -- the log ------------------------------------------------------------------------------


def jsonable(value: Any, depth: int = 0) -> Any:
    if value is None or isinstance(value, (bool, int, str)):
        return value
    if isinstance(value, float):
        return value if math.isfinite(value) else repr(value)
    if isinstance(value, (list, tuple)) and depth < 6:
        return [jsonable(v, depth + 1) for v in value]
    if isinstance(value, dict) and depth < 6:
        return {str(k): jsonable(v, depth + 1) for k, v in value.items()}
    return {"object": type(value).__name__}


def error_record(error: BaseException) -> dict[str, Any]:
    record: dict[str, Any] = {"class": type(error).__name__, "text": str(error)[:400]}
    hresult = getattr(error, "hresult", None)
    if (
        hresult is None
        and getattr(error, "args", None)
        and isinstance(error.args[0], int)
    ):
        hresult = error.args[0]
    if hresult is not None:
        record["hresult"] = hresult
    excepinfo = getattr(error, "excepinfo", None)
    if excepinfo is None and len(getattr(error, "args", ())) > 2:
        excepinfo = error.args[2]
    if isinstance(excepinfo, tuple) and len(excepinfo) > 5:
        record["scode"] = excepinfo[5]
    return record


def is_number(value: Any) -> bool:
    """A finite number that is not HYSYS's unknown value."""
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
        and value != UNKNOWN
    )


@dataclass
class Recorder:
    """Writes one JSON line per event to the probe's log, with the time since the start.
    Thread-safe: the session's timers and the wall watchdog write from their threads."""

    path: Path
    clock: Callable[[], float] = time.monotonic
    t0: float = field(default=0.0)
    lines: int = 0
    after_kill: bool = False

    def __post_init__(self) -> None:
        self.t0 = self.clock()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()

    def event(self, event: str, **record: Any) -> None:
        line = {
            "probe": PROBE,
            "t": round(self.clock() - self.t0, 3),
            "utc": utc(),
            "event": event,
        }
        line.update({k: jsonable(v) for k, v in record.items()})
        with self._lock:
            with open(self.path, "a", encoding="utf-8", newline="\n") as handle:
                handle.write(json.dumps(line, ensure_ascii=False) + "\n")
            self.lines += 1

    def session_log(self, event: str, record: dict) -> None:
        self.event(f"session.{event}", **record)

    def call(self, part: str, label: str, fn: Callable[[], Any]) -> tuple[bool, Any]:
        """Run one COM step; log its value or its error; never raise an Exception. A call
        made after a kill of the session's process is marked ``after_kill``."""
        started = self.clock()
        extra = {"after_kill": True} if self.after_kill else {}
        try:
            value = fn()
        except Exception as error:  # noqa: BLE001 - a failed member is a finding
            self.event(
                "call",
                part=part,
                what=label,
                ok=False,
                seconds=round(self.clock() - started, 3),
                error=error_record(error),
                **extra,
            )
            return False, None
        self.event(
            "call",
            part=part,
            what=label,
            ok=True,
            seconds=round(self.clock() - started, 3),
            value=value,
            **extra,
        )
        return True, value


class LoggingTable:
    """The session's process table, with every kill logged (the kill runs on a timer's
    thread); listing and reading are passed through unchanged."""

    def __init__(self, table: Any, rec: Recorder) -> None:
        self.table, self.rec = table, rec

    def listed(self):
        return self.table.listed()

    def entries(self, pids):
        return self.table.entries(pids)

    def kill(self, pid: int, started: int) -> bool:
        self.rec.event("kill", pid=pid, started=started)
        self.rec.after_kill = True
        done = self.table.kill(pid, started)
        self.rec.event("kill_done", pid=pid, reported=bool(done))
        return done


# -- the parts ------------------------------------------------------------------------------


@dataclass
class Context:
    session: HysysSession
    rec: Recorder
    release_s: float
    column: str
    sleep: Callable[[float], None] = time.sleep
    components: list[str] = field(default_factory=list)

    @property
    def case(self) -> Any:
        if self.session.case is None:
            raise SessionError("the case is gone (a deadline ended the process)")
        return self.session.case

    @property
    def flowsheet(self) -> Any:
        return self.case.Flowsheet


def fractions(ctx: Context, wanted: Mapping[str, float]) -> list[float]:
    """A mole-fraction vector in the package's component order; the named components
    that the package lacks are spread over the ones it has."""
    names = ctx.components
    if not names:
        raise SessionError("the fluid package's component names were not read")
    present = {n: v for n, v in wanted.items() if n in names}
    if not present:
        return [1.0 / len(names)] * len(names)
    total = sum(present.values())
    return [present.get(n, 0.0) / total for n in names]


def held(
    ctx: Context, part: str, steps: Sequence[tuple[str, Callable[[], Any]]]
) -> list[bool]:
    """Hold the solver, make each step (logged; a failed step does not stop the others),
    release under the release deadline and wait for the solve to settle (``IsSolving``
    read until False, inside the same deadline)."""
    session, rec = ctx.session, ctx.rec
    rec.event("hold", part=part, steps=[label for label, _ in steps])
    session.hold()
    results = []
    try:
        for label, fn in steps:
            ok, _ = rec.call(part, label, fn)
            results.append(ok)
    finally:
        started = rec.clock()
        with session.deadline(ctx.release_s):
            session.release()
            reads = 0
            while True:
                reads += 1
                try:
                    solving = bool(session.case.Solver.IsSolving)
                except Exception as error:  # noqa: BLE001 - recorded; the reads go on
                    rec.event("is_solving_failed", part=part, error=error_record(error))
                    break
                if not solving:
                    break
                ctx.sleep(SETTLE_POLL_S)
        rec.event(
            "release",
            part=part,
            seconds=round(rec.clock() - started, 3),
            is_solving_reads=reads,
        )
    return results


def read_stream(ctx: Context, part: str, stream: Any, label: str) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for member, unit in (
        ("Temperature", "C"),
        ("Pressure", "kPa"),
        ("MolarFlow", "kgmole/h"),
    ):
        ok, known = ctx.rec.call(
            part,
            f"{label}.{member}.IsKnown",
            lambda m=member: getattr(stream, m).IsKnown,
        )
        ok2, value = ctx.rec.call(
            part,
            f"{label}.{member}.GetValue({unit!r})",
            lambda m=member, u=unit: getattr(stream, m).GetValue(u),
        )
        out[member] = {"known": known if ok else None, "value": value if ok2 else None}
    return out


def new_feed(
    ctx: Context,
    part: str,
    name: str,
    t_c: float,
    p_kpa: float,
    comp: Mapping[str, float],
):
    streams = ctx.flowsheet.MaterialStreams
    ok, feed = ctx.rec.call(
        part, f"MaterialStreams.Add({name!r})", lambda: streams.Add(name)
    )
    if not ok:
        raise SessionError(f"{name}: the stream could not be added")
    vector = fractions(ctx, comp)
    steps = [
        (
            f"{name}.Temperature.SetValue({t_c}, 'C')",
            lambda: feed.Temperature.SetValue(t_c, "C"),
        ),
        (
            f"{name}.Pressure.SetValue({p_kpa}, 'kPa')",
            lambda: feed.Pressure.SetValue(p_kpa, "kPa"),
        ),
        (
            f"{name}.MolarFlow.SetValue({FEED_FLOW_KGMOLE_H}, 'kgmole/h')",
            lambda: feed.MolarFlow.SetValue(FEED_FLOW_KGMOLE_H, "kgmole/h"),
        ),
        (
            f"{name}.ComponentMolarFraction.SetValues({vector}, '')",
            lambda: feed.ComponentMolarFraction.SetValues(vector, ""),
        ),
    ]
    return feed, steps


def new_unit(
    ctx: Context,
    part: str,
    name: str,
    type_: str,
    feed: Any,
    product_name: str,
    energy_name: str | None,
):
    """Add a unit and its product (and energy) stream; return the handles and the attach steps."""
    fs = ctx.flowsheet
    ok, product = ctx.rec.call(
        part,
        f"MaterialStreams.Add({product_name!r})",
        lambda: fs.MaterialStreams.Add(product_name),
    )
    ok_u, unit = ctx.rec.call(
        part,
        f"Operations.Add({name!r}, {type_!r})",
        lambda: fs.Operations.Add(name, type_),
    )
    if not (ok and ok_u):
        raise SessionError(f"{name}: the unit or its product stream could not be added")
    ctx.rec.call(part, f"{name}.TypeName", lambda: unit.TypeName)
    steps = [
        (f"{name}.FeedStream", lambda: setattr(unit, "FeedStream", feed)),
        (f"{name}.ProductStream", lambda: setattr(unit, "ProductStream", product)),
    ]
    energy = None
    if energy_name is not None:
        ok_e, energy = ctx.rec.call(
            part,
            f"EnergyStreams.Add({energy_name!r})",
            lambda: fs.EnergyStreams.Add(energy_name),
        )
        if ok_e:
            steps.append(
                (f"{name}.EnergyStream", lambda: setattr(unit, "EnergyStream", energy))
            )
    return unit, product, energy, steps


def one_unit(
    ctx: Context,
    part: str,
    tag: str,
    type_: str,
    t_c: float,
    p_kpa: float,
    comp: Mapping[str, float],
    spec: Callable[[Any, Any, Any], list[tuple[str, Callable[[], Any]]]],
    *,
    energy: bool,
    reads: Callable[[Any, Any, Any], None] | None = None,
) -> dict[str, Any]:
    """A new unit with its own feed, product (and energy) stream, specified by ``spec`` in
    the same hold as its feed and its attachments; the product read after the release."""
    feed, feed_steps = new_feed(ctx, part, f"P20{part} {tag} Feed", t_c, p_kpa, comp)
    unit, out, q, attach = new_unit(
        ctx,
        part,
        f"P20{part} {tag}",
        type_,
        feed,
        f"P20{part} {tag} Out",
        f"P20{part} Q-{tag}" if energy else None,
    )
    if energy and q is None:
        raise SessionError(f"{tag}: the energy stream could not be added")
    held(ctx, part, feed_steps + attach + spec(unit, out, q))
    result = read_stream(ctx, part, out, f"P20{part} {tag} Out")
    if reads is not None:
        reads(unit, out, q)
    return result


def part_a_valve(ctx: Context) -> dict[str, Any]:
    p, rec = "a", ctx.rec

    def drop_read(tag):
        return lambda unit, out, q: rec.call(
            p,
            f"P20a {tag}.PressureDrop.GetValue('kPa')",
            lambda: unit.PressureDrop.GetValue("kPa"),
        )

    return {
        "outlet_pressure": one_unit(
            ctx,
            p,
            "VLV-1",
            "valveop",
            50.0,
            500.0,
            LIQUID,
            lambda unit, out, q: [
                (
                    "P20a VLV-1 Out.Pressure.SetValue(300, 'kPa')",
                    lambda: out.Pressure.SetValue(300.0, "kPa"),
                )
            ],
            energy=False,
            reads=drop_read("VLV-1"),
        ),
        "pressure_drop": one_unit(
            ctx,
            p,
            "VLV-2",
            "valveop",
            50.0,
            500.0,
            LIQUID,
            lambda unit, out, q: [
                (
                    "P20a VLV-2.PressureDrop.SetValue(150, 'kPa')",
                    lambda: unit.PressureDrop.SetValue(150.0, "kPa"),
                )
            ],
            energy=False,
            reads=drop_read("VLV-2"),
        ),
        "pressure_drop_value": one_unit(
            ctx,
            p,
            "VLV-3",
            "valveop",
            50.0,
            500.0,
            LIQUID,
            lambda unit, out, q: [
                (
                    "P20a VLV-3.PressureDropValue = 100",
                    lambda: setattr(unit, "PressureDropValue", 100.0),
                )
            ],
            energy=False,
            reads=drop_read("VLV-3"),
        ),
    }


def part_b_heater(ctx: Context) -> dict[str, Any]:
    p, rec = "b", ctx.rec

    def duty_reads(tag):
        def reads(unit, out, q):
            rec.call(p, f"P20b {tag}.DutyValue (get)", lambda: unit.DutyValue)
            rec.call(
                p,
                f"P20b Q-{tag}.HeatFlow.GetValue('kW')",
                lambda: q.HeatFlow.GetValue("kW"),
            )

        return reads

    return {
        "heat_flow": one_unit(
            ctx,
            p,
            "E-1",
            "heaterop",
            50.0,
            500.0,
            LIQUID,
            lambda unit, out, q: [
                (
                    "P20b E-1.PressureDrop.SetValue(0, 'kPa')",
                    lambda: unit.PressureDrop.SetValue(0.0, "kPa"),
                ),
                (
                    "P20b Q-E-1.HeatFlow.SetValue(500, 'kW')",
                    lambda: q.HeatFlow.SetValue(500.0, "kW"),
                ),
            ],
            energy=True,
            reads=duty_reads("E-1"),
        ),
        "duty_value": one_unit(
            ctx,
            p,
            "E-2",
            "heaterop",
            50.0,
            500.0,
            LIQUID,
            lambda unit, out, q: [
                (
                    "P20b E-2.PressureDrop.SetValue(0, 'kPa')",
                    lambda: unit.PressureDrop.SetValue(0.0, "kPa"),
                ),
                ("P20b E-2.DutyValue = 300", lambda: setattr(unit, "DutyValue", 300.0)),
            ],
            energy=True,
            reads=duty_reads("E-2"),
        ),
    }


def _mover_pair(
    ctx: Context,
    tag: str,
    type_: str,
    t_c: float,
    p_in: float,
    p_out: float,
    p_out2: float,
    comp,
    eff_member: str,
):
    p, rec = "c", ctx.rec

    def duty_read(name):
        return lambda unit, out, q: rec.call(
            p,
            f"P20c Q-{name}.HeatFlow.GetValue('kW')",
            lambda: q.HeatFlow.GetValue("kW"),
        )

    first, second = f"{tag}-1", f"{tag}-2"
    return {
        "outlet_pressure": one_unit(
            ctx,
            p,
            first,
            type_,
            t_c,
            p_in,
            comp,
            lambda unit, out, q: [
                (
                    f"P20c {first}.{eff_member} = 75",
                    lambda: setattr(unit, eff_member, 75.0),
                ),
                (
                    f"P20c {first} Out.Pressure.SetValue({p_out}, 'kPa')",
                    lambda: out.Pressure.SetValue(p_out, "kPa"),
                ),
            ],
            energy=True,
            reads=duty_read(first),
        ),
        "product_pressure_value": one_unit(
            ctx,
            p,
            second,
            type_,
            t_c,
            p_in,
            comp,
            lambda unit, out, q: [
                (
                    f"P20c {second}.{eff_member} = 75",
                    lambda: setattr(unit, eff_member, 75.0),
                ),
                (
                    f"P20c {second}.ProductPressureValue = {p_out2}",
                    lambda: setattr(unit, "ProductPressureValue", p_out2),
                ),
            ],
            energy=True,
            reads=duty_read(second),
        ),
    }


def part_c_pump_compressor(ctx: Context) -> dict[str, Any]:
    return {
        "pump": _mover_pair(
            ctx,
            "P",
            "pumpop",
            50.0,
            200.0,
            800.0,
            900.0,
            LIQUID,
            "AdiabaticEfficiencyValue",
        ),
        "compressor": _mover_pair(
            ctx,
            "K",
            "compressor",
            40.0,
            2000.0,
            2500.0,
            2600.0,
            GAS,
            "CompAdiabaticEffValue",
        ),
    }


def _find_spec(names: Sequence[str], exact: str, words: Sequence[str]) -> str | None:
    if exact in names:
        return exact
    for name in names:
        low = name.lower()
        if all(w in low for w in words):
            return name
    return None


def part_d_column(ctx: Context) -> dict[str, Any]:
    p, rec = "d", ctx.rec
    fs = ctx.flowsheet
    ok, op = rec.call(
        p, f"Operations.Item({ctx.column!r})", lambda: fs.Operations.Item(ctx.column)
    )
    if not ok:
        raise SessionError(f"no column {ctx.column!r} on the copy")
    ok, cf = rec.call(p, "ColumnFlowsheet", lambda: op.ColumnFlowsheet)
    if not ok:
        raise SessionError("the column flowsheet could not be read")
    specs = cf.Specifications
    _, names = rec.call(p, "Specifications.Names", lambda: list(specs.Names))
    _, active0 = rec.call(
        p, "ActiveSpecifications.Names", lambda: list(cf.ActiveSpecifications.Names)
    )
    names, active0 = list(names or []), list(active0 or [])
    types = {}
    for name in names:
        ok_t, types[name] = rec.call(
            p,
            f"Specifications.Item({name!r}).TypeName",
            lambda n=name: specs.Item(n).TypeName,
        )
    state = {}
    for member in (
        "CfsConverged",
        "DegreesOfFreedom",
        "RefluxRatio",
        "MaximumIterations",
    ):
        _, state[member] = rec.call(
            p, f"cf.{member} (initial)", lambda m=member: getattr(cf, m)
        )
    _, reflux = rec.call(p, "cf.RefluxRatio (start value)", lambda: cf.RefluxRatio)
    _, distillate = rec.call(
        p,
        "TopLiquidProduct.MolarFlow.GetValue('kgmole/h') (start value)",
        lambda: op.TopLiquidProduct.MolarFlow.GetValue("kgmole/h"),
    )
    rr_name = _find_spec(names, "Reflux Ratio", ("reflux",))
    d_name = _find_spec(names, "Distillate Rate", ("dist",))
    replaced = [n for n in active0 if types.get(n) in D0_SPEC_TYPES]
    kept = [n for n in active0 if n not in replaced]
    result: dict[str, Any] = {
        "names": names,
        "types": types,
        "active0": active0,
        "replaced": replaced,
        "kept": kept,
        "initial": state,
        "reflux_spec": rr_name,
        "distillate_spec": d_name,
    }
    rec.call(
        p,
        f"cf.MaximumIterations = {COLUMN_CAP}",
        lambda: setattr(cf, "MaximumIterations", COLUMN_CAP),
    )
    if (
        rr_name is None
        or d_name is None
        or not (is_number(reflux) and reflux > 0)
        or not (is_number(distillate) and distillate > 0)
    ):
        result["skipped"] = (
            "no reflux-ratio or distillate-rate spec, or no start value above zero"
        )
        return result
    steps = [
        (
            f"{rr_name}.GoalValue = {reflux}",
            lambda: setattr(specs.Item(rr_name), "GoalValue", reflux),
        ),
        (
            f"{d_name}.Goal.SetValue({distillate}, 'kgmole/h')",
            lambda: specs.Item(d_name).Goal.SetValue(distillate, "kgmole/h"),
        ),
    ]
    steps += [
        (f"{n}.IsActive = False", lambda n=n: setattr(specs.Item(n), "IsActive", False))
        for n in replaced
    ]
    steps += [
        (f"{n}.IsActive = True", lambda n=n: setattr(specs.Item(n), "IsActive", True))
        for n in (rr_name, d_name)
    ]
    held(ctx, p, steps)
    result["start_pair"] = _run_column(ctx, p, cf, specs)
    back = [
        (f"{n}.IsActive = False", lambda n=n: setattr(specs.Item(n), "IsActive", False))
        for n in (rr_name, d_name)
        if n not in active0
    ]
    back += [
        (f"{n}.IsActive = True", lambda n=n: setattr(specs.Item(n), "IsActive", True))
        for n in replaced
    ]
    held(ctx, p, back)
    result["switched_back"] = _run_column(ctx, p, cf, specs)
    return result


def _run_column(ctx: Context, p: str, cf: Any, specs: Any) -> dict[str, Any]:
    rec, out = ctx.rec, {}
    _, out["active"] = rec.call(
        p, "ActiveSpecifications.Names", lambda: list(cf.ActiveSpecifications.Names)
    )
    _, out["dof_after_release"] = rec.call(
        p, "cf.DegreesOfFreedom (after the release)", lambda: cf.DegreesOfFreedom
    )
    started = rec.clock()
    with ctx.session.deadline(COLUMN_RUN_S):
        out["run_ok"], _ = rec.call(p, "cf.Run()", lambda: cf.Run())
    out["run_seconds"] = round(rec.clock() - started, 3)
    for member in (
        "CfsConverged",
        "DegreesOfFreedom",
        "RefluxRatio",
        "CurrentIteration",
    ):
        _, out[member] = rec.call(p, f"cf.{member}", lambda m=member: getattr(cf, m))
    for name in out["active"] or []:
        rec.call(p, f"{name}.ErrorValue", lambda n=name: specs.Item(n).ErrorValue)
    return out


MW_STREAM = (
    ("MolecularWeight.GetValue('')", lambda s: s.MolecularWeight.GetValue("")),
    ("MolecularWeightValue", lambda s: s.MolecularWeightValue),
    ("MolecularWeight.Value", lambda s: s.MolecularWeight.Value),
)
MW_COMPONENT = (
    ("MolecularWeight", lambda c: c.MolecularWeight),
    ("MolecularWeightValue", lambda c: c.MolecularWeightValue),
    ("MolecularWeight.GetValue('')", lambda c: c.MolecularWeight.GetValue("")),
    ("MolecularWeight.Value", lambda c: c.MolecularWeight.Value),
    ("NormalBoilingPoint", lambda c: c.NormalBoilingPoint),
    ("NormalBoilingPointValue", lambda c: c.NormalBoilingPointValue),
    ("NormalBoilingPoint.GetValue('C')", lambda c: c.NormalBoilingPoint.GetValue("C")),
    ("BoilingPoint", lambda c: c.BoilingPoint),
)


def part_e_molecular_weight(ctx: Context) -> dict[str, Any]:
    """A name works only when it reads a finite number that is not -32767."""
    p, rec = "e", ctx.rec
    works: dict[str, list[str]] = {"stream": [], "component": []}
    feed, feed_steps = new_feed(ctx, p, "P20e MW Feed", 50.0, 500.0, LIQUID)
    held(ctx, p, feed_steps)
    for label, fn in MW_STREAM:
        ok, value = rec.call(p, f"stream.{label}", lambda f=fn: f(feed))
        if ok and is_number(value):
            works["stream"].append(label)
    ok, components = rec.call(
        p,
        "FluidPackages.Item(0).Components",
        lambda: ctx.case.BasisManager.FluidPackages.Item(0).Components,
    )
    if ok:
        for key in (ctx.components[0] if ctx.components else "Benzene", 0):
            ok_c, comp = rec.call(
                p, f"Components.Item({key!r})", lambda k=key: components.Item(k)
            )
            if not ok_c:
                continue
            for label, fn in MW_COMPONENT:
                ok_m, value = rec.call(
                    p, f"component[{key!r}].{label}", lambda f=fn, c=comp: f(c)
                )
                if ok_m and is_number(value) and label not in works["component"]:
                    works["component"].append(label)
    return works


def part_f_unsolved(ctx: Context) -> dict[str, Any]:
    p, rec = "f", ctx.rec
    feed, feed_steps = new_feed(ctx, p, "P20f Valve Feed", 50.0, 500.0, LIQUID)
    valve, out, _, attach = new_unit(
        ctx, p, "P20f VLV", "valveop", feed, "P20f Valve Out", None
    )
    held(ctx, p, feed_steps + attach)
    result = read_stream(ctx, p, out, "P20f Valve Out")
    _, result["pressure_value"] = rec.call(
        p, "P20f Valve Out.Pressure.Value", lambda: out.Pressure.Value
    )
    _, result["pressure_drop_known"] = rec.call(
        p, "P20f VLV.PressureDrop.IsKnown", lambda: valve.PressureDrop.IsKnown
    )
    return result


PART_FUNCS: dict[str, Callable[[Context], dict[str, Any]]] = {
    "a": part_a_valve,
    "b": part_b_heater,
    "c": part_c_pump_compressor,
    "d": part_d_column,
    "e": part_e_molecular_weight,
    "f": part_f_unsolved,
}


def read_components(ctx: Context) -> None:
    ok, names = ctx.rec.call(
        "prelude",
        "BasisManager.FluidPackages.Item(0).Components.Names",
        lambda: list(ctx.case.BasisManager.FluidPackages.Item(0).Components.Names),
    )
    ctx.components = [str(n) for n in names] if ok and names else []


def run_parts(
    ctx: Context,
    parts: Sequence[str],
    *,
    wall_end: float,
    part_deadlines: Mapping[str, float] = PART_DEADLINE_S,
) -> dict[str, str]:
    """Each part under min(its deadline, the time left before ``wall_end``); one restart
    after a part that timed out, only when a start, a reopen and one part still fit."""
    rec, session = ctx.rec, ctx.session
    outcomes: dict[str, str] = {}
    restarts = 0
    with session.deadline(60.0):
        read_components(ctx)
    for key in parts:
        left = wall_end - rec.clock()
        deadline = min(part_deadlines[key], left)
        if deadline < MIN_PART_S:
            rec.event(
                "part_skipped",
                part=key,
                reason="the wall deadline leaves too little time",
                left_s=round(left, 3),
            )
            outcomes[key] = "skipped"
            continue
        rec.event("part_start", part=key, deadline_s=round(deadline, 3))
        started = rec.clock()
        try:
            with session.deadline(deadline):
                result = PART_FUNCS[key](ctx)
            outcomes[key] = "done"
            rec.event(
                "part_end",
                part=key,
                outcome="done",
                seconds=round(rec.clock() - started, 3),
                result=result,
            )
        except SessionTimeout as error:
            outcomes[key] = "timeout"
            rec.event(
                "part_end",
                part=key,
                outcome="timeout",
                seconds=round(rec.clock() - started, 3),
                error=error_record(error),
            )
            if (
                restarts >= MAX_RESTARTS
                or wall_end - rec.clock() < RESTART_NEEDS_S + MIN_PART_S
            ):
                rec.event(
                    "stop",
                    reason="a part timed out and no restart is left or fits before the wall deadline",
                )
                break
            restarts += 1
            try:
                session.restart()
                rec.after_kill = False
                rec.event("restarted", count=restarts)
                with session.deadline(60.0):
                    read_components(ctx)
            except Exception as restart_error:  # noqa: BLE001 - recorded; the probe ends
                rec.event("restart_failed", error=error_record(restart_error))
                raise
        except SessionError as error:
            outcomes[key] = "session_error"
            rec.event(
                "part_end",
                part=key,
                outcome="session_error",
                seconds=round(rec.clock() - started, 3),
                error=error_record(error),
            )
            if session.case is None:
                rec.event("stop", reason="the session has no case")
                break
        except Exception as error:  # noqa: BLE001 - a part's own failure is a finding
            outcomes[key] = "error"
            rec.event(
                "part_end",
                part=key,
                outcome="error",
                seconds=round(rec.clock() - started, 3),
                error=error_record(error),
            )
    rec.event(
        "part_g",
        outcome="not run",
        reason="run 6 has no conversion reactor; adding one is not a read",
    )
    return outcomes


# -- the whole run -------------------------------------------------------------------------


@dataclass
class Paths:
    base: Path
    runs_root: Path
    marker: Path
    results_dir: Path
    protected_dir: Path


def write_marker(
    marker: Path,
    *,
    command: str,
    account: str,
    start: str,
    deadline_min: float,
    work: Path,
) -> None:
    others = (
        sorted(p.name for p in marker.parent.glob("HYSYS_IN_USE_*.md"))
        if marker.parent.is_dir()
        else []
    )
    if others:
        raise GateRefused(
            f"another HYSYS marker is present in {marker.parent}: {others}"
        )
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.write_text(
        "\n".join(
            [
                f"# HYSYS in use: {STREAM}, probe 20",
                "",
                f"- stream: {STREAM}",
                f"- account: {account}",
                f"- command: {command}",
                f"- start (UTC): {start}",
                f"- wall deadline: {deadline_min} min",
                f"- input copy: {work}",
                "",
            ]
        ),
        encoding="utf-8",
    )


class Finish:
    """The end of the probe, made once: by the main thread, or by the wall watchdog."""

    def __init__(
        self,
        rec: Recorder,
        paths: Paths,
        folder: Path,
        protected: Mapping[str, str],
        before: Mapping[str, Any],
        base_sha256: str,
        log_path: Path,
    ):
        self.rec, self.paths, self.folder = rec, paths, folder
        self.protected, self.before, self.base_sha256, self.log_path = (
            protected,
            before,
            base_sha256,
            log_path,
        )
        self.lock = threading.Lock()
        self.done = False

    def write(self, code: int, *, remove_marker: bool) -> int:
        after = protected_hashes(self.paths.protected_dir, self.protected)
        self.rec.event("protected_after", sha256=after, equal=after == self.before)
        if after != self.before:
            code = EXIT_HASH_AFTER
        if remove_marker:
            self.paths.marker.unlink(missing_ok=True)
            self.rec.event("marker_removed", path=str(self.paths.marker))
        else:
            self.rec.event(
                "marker_kept",
                path=str(self.paths.marker),
                reason="the session's own HYSYS may still run",
            )
        (self.folder / "probe20_gate.json").write_text(
            json.dumps(
                {
                    "protected_before": self.before,
                    "protected_after": after,
                    "base_sha256": self.base_sha256,
                    "log": str(self.log_path),
                    "exit": code,
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        self.rec.event("probe_end", exit=code, run_folder=str(self.folder))
        self.done = True
        return code


def wall_watchdog_action(
    session: HysysSession,
    finish: Finish,
    exit_fn: Callable[[int], Any],
    phase: Mapping[str, Any],
) -> Callable[[], None]:
    """What the wall deadline does: kill only the session's own process (never one whose
    start is pending), then finish and end the probe. The marker stays when a start is
    pending or the own process cannot be told to have ended."""

    def action() -> None:
        with finish.lock:
            if finish.done:
                return
            rec = finish.rec
            pid, started = session.own_pid, session.own_started
            rec.event("wall_deadline", pid=pid, started=started)
            own_gone = pid is None and not phase.get("starting")
            if pid is not None and started is not None:
                try:
                    session.processes.kill(pid, started)
                except Exception as error:  # noqa: BLE001 - recorded
                    rec.event("wall_kill_failed", error=error_record(error))
                try:
                    now = census(session.processes)
                    own_gone = pid not in now.running or now.started.get(pid) != started
                except Exception as error:  # noqa: BLE001 - counted as still running
                    rec.event("wall_census_failed", error=error_record(error))
                    own_gone = False
            finish.write(EXIT_WALL, remove_marker=own_gone)
        exit_fn(EXIT_WALL)

    return action


def run_probe(
    paths: Paths,
    *,
    parts: Sequence[str] = PARTS,
    deadline_min: float = WALL_DEADLINE_MIN,
    release_s: float = RELEASE_S,
    column: str = COLUMN,
    account: str = "not given",
    base_sha256: str = RUN6_SHA256,
    protected: Mapping[str, str] = PROTECTED,
    session_factory: Callable[[Callable[[str, dict], None]], HysysSession]
    | None = None,
    clock: Callable[[], float] = time.monotonic,
    timer: Callable[[float, Callable[[], None]], Any] = threading.Timer,
    sleep: Callable[[float], None] = time.sleep,
    exit_fn: Callable[[int], Any] = os._exit,
    command: str = "",
    stamp: str | None = None,
) -> tuple[int, Path]:
    """The probe with its light gate; returns (exit code, log path)."""
    stamp = stamp or dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d_%H%M%S")
    log_path = paths.results_dir / f"probe20_{stamp}.jsonl"
    refuse_protected(log_path, "the log")
    rec = Recorder(log_path, clock=clock)
    rec.event(
        "probe_start",
        stream=STREAM,
        account=account,
        command=command,
        parts=list(parts),
        deadline_min=deadline_min,
        release_s=release_s,
    )
    run_id = new_run_id()
    folder = paths.runs_root / "new_probe20" / run_id
    work = folder / "work.hsc"
    marker_written = False
    before: dict[str, Any] = {}
    try:
        refuse_protected(paths.base, "the base")
        refuse_protected(work, "the work copy")
        before = protected_hashes(paths.protected_dir, protected)
        rec.event("protected_before", folder=str(paths.protected_dir), sha256=before)
        wrong = [n for n, h in before.items() if h != protected[n]]
        if wrong:
            raise GateRefused(f"protected case hash differs or is missing: {wrong}")
        source_hash = sha256_file(paths.base) if paths.base.is_file() else None
        rec.event("base", path=str(paths.base), sha256=source_hash)
        if source_hash != base_sha256:
            raise GateRefused(
                f"the base's SHA-256 is {source_hash}, expected {base_sha256}"
            )
        write_marker(
            paths.marker,
            command=command,
            account=account,
            start=utc(),
            deadline_min=deadline_min,
            work=work,
        )
        marker_written = True
        rec.event("marker_written", path=str(paths.marker))
        folder.mkdir(parents=True, exist_ok=False)
        shutil.copyfile(paths.base, work)
        copy_hash = sha256_file(work)
        rec.event("copy", path=str(work), sha256=copy_hash)
        if copy_hash != base_sha256:
            raise GateRefused("the copy's SHA-256 differs from the base's")
    except (GateRefused, OSError) as error:
        rec.event("gate_refused", error=error_record(error))
        if marker_written:
            paths.marker.unlink(missing_ok=True)
            rec.event("marker_removed", path=str(paths.marker))
        return EXIT_GATE, log_path

    code = EXIT_OK
    session = (session_factory or (lambda log: HysysSession(log=log)))(rec.session_log)
    session.processes = LoggingTable(session.processes, rec)
    finish = Finish(rec, paths, folder, protected, before, base_sha256, log_path)
    started_at = rec.clock()
    phase: dict[str, Any] = {"starting": False}
    watchdog = timer(
        deadline_min * 60.0, wall_watchdog_action(session, finish, exit_fn, phase)
    )
    watchdog.daemon = True
    watchdog.start()
    wall_end = started_at + deadline_min * 60.0 - QUIT_RESERVE_S
    try:
        try:
            phase["starting"] = True
            session.start()
        except StartRefused as error:
            phase["starting"] = False
            rec.event("start_refused", error=error_record(error))
            code = EXIT_START
        except Exception as error:  # noqa: BLE001 - SessionTimeout, a clean-up SessionError, a COM error
            rec.event("start_failed", error=error_record(error))
            code = EXIT_SESSION
        else:
            phase["starting"] = False
            try:
                with session.deadline(120.0):
                    session.open(refuse_protected(work, "the case to open"))
                ctx = Context(
                    session=session,
                    rec=rec,
                    release_s=release_s,
                    column=column,
                    sleep=sleep,
                )
                outcomes = run_parts(ctx, parts, wall_end=wall_end)
                rec.event("outcomes", outcomes=outcomes)
            except Exception as error:  # noqa: BLE001 - a session error, a failed restart
                rec.event("session_error", error=error_record(error))
                code = EXIT_SESSION
    finally:
        try:
            if session.case is not None:
                with session.deadline(60.0):
                    session.close()
                rec.event("closed_unsaved")
        except Exception as error:  # noqa: BLE001 - recorded; the quit follows
            rec.event("close_failed", error=error_record(error))
        try:
            session.quit()
        except Exception as error:  # noqa: BLE001 - recorded
            rec.event("quit_failed", error=error_record(error))
            code = EXIT_SESSION
        with finish.lock:
            if not finish.done:
                own_left = session.own_pid is not None
                code = finish.write(code, remove_marker=not own_left)
        watchdog.cancel()
    return code, log_path


def main(argv: Sequence[str] | None = None) -> int:
    main_root = main_checkout()
    parser = argparse.ArgumentParser(
        description="Probe 20 (stream B-S1) on a copy of run 6's base.hsc."
    )
    parser.add_argument(
        "--marker",
        type=Path,
        required=True,
        help="the absolute path of logs\\notes_<machine>\\HYSYS_IN_USE_B-S1.md in the main checkout",
    )
    parser.add_argument(
        "--account",
        default="not given",
        help="the account the run is made under, for the marker",
    )
    parser.add_argument("--base", type=Path, default=main_root / RUN6)
    parser.add_argument("--runs-root", type=Path, default=main_root / "runs")
    parser.add_argument(
        "--results-dir", type=Path, default=ROOT / "tools" / "hysys_probes" / "results"
    )
    parser.add_argument(
        "--protected-dir",
        type=Path,
        default=main_root / "tools" / "hysys_probes" / "results",
    )
    parser.add_argument("--deadline-min", type=float, default=WALL_DEADLINE_MIN)
    parser.add_argument("--release-s", type=float, default=RELEASE_S)
    parser.add_argument("--column", default=COLUMN)
    parser.add_argument("--parts", default=",".join(PARTS))
    args = parser.parse_args(argv)
    parts = [p.strip() for p in args.parts.split(",") if p.strip()]
    unknown = [p for p in parts if p not in PART_FUNCS]
    if unknown:
        parser.error(f"unknown parts {unknown}; choose from {list(PART_FUNCS)}")
    if not args.marker.is_absolute():
        parser.error(
            "--marker must be an absolute path (the main checkout's logs folder)"
        )
    if not 5 < args.deadline_min <= 60 or not 0 < args.release_s <= 600:
        parser.error("--deadline-min must lie in (5, 60] and --release-s in (0, 600]")
    paths = Paths(
        args.base, args.runs_root, args.marker, args.results_dir, args.protected_dir
    )
    code, log_path = run_probe(
        paths,
        parts=parts,
        deadline_min=args.deadline_min,
        release_s=args.release_s,
        column=args.column,
        account=args.account,
        command=" ".join([Path(sys.executable).name, *sys.argv]),
    )
    print(json.dumps({"probe": PROBE, "exit": code, "log": str(log_path)}))
    return code


if __name__ == "__main__":
    sys.exit(main())
