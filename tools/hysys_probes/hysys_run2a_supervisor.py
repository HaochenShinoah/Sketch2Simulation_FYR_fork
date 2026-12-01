"""Private host for the one owner-issued cs4 Route A qualification. Importing it starts nothing."""

from __future__ import annotations

import hashlib
import importlib.abc
import importlib.machinery
import importlib.util
import json
import math
import os
import queue
import re
import secrets
import subprocess
import sys
import threading
import time
import traceback
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

ROOT = Path(r"C:\work\Sketch2Simulation_FYR_fork")
RUNS = Path(r"C:\work\S2S_codex_work\runs")
MARKER = Path(
    r"C:\Users\haoch\AppData\Local\Claude-Data\claude_pzs8sxrjxfjjc\side-session-notes\local_32b3db0d-3163-4422-8584-e6563abb5390\HYSYS_RUN_IN_PROGRESS.md"
)
LOCAL_MARKER = ROOT / "logs/codex_notes/HYSYS_RUN_IN_PROGRESS.md"
BASE_PYTHON = Path(r"C:\Users\haoch\AppData\Local\Python\pythoncore-3.13-64\python.exe")
ASPEN = Path(r"C:\Program Files\AspenTech\Aspen HYSYS V11.0\AspenHysys.exe")
VENV = ROOT / ".venv"
SCRIPTS = ROOT / "tools/hysys_probes"
PROFILE = "cs4-full-study-2a-route-a-v1"
PROTOCOL = "run2a-owner-v1"
TICKET_FIELDS = set(
    "protocol registration_uuid origin_qpc qpc_frequency origin_utc owner_pid owner_birth owner_image root attempt_dir release_sha256 source_pins d1_run_id python_image aspen_image marker_path reservation_sha256".split()
)
OUTPUTS = (
    "base.hsc",
    "d1_record.json",
    "gate_record.json",
    "match_report.json",
    "spec_manifest.json",
)
SLOTS = {"worker": 1, "generation_1": 2, "postflight": 3}
MAX_FRAME = 128 * 1024 * 1024


if __name__ != "__main__":
    from tools.hysys_probes import hysys_run2a_control as c


def ticket_location(path):
    """Check the only allowed owner input location before reading bytes or project code."""
    b = path.parent
    if (
        path != path.absolute()
        or b.parent != RUNS
        or path.name != "owner_ticket.json"
        or not re.fullmatch(r"x2_run2a_[0-9]{8}T[0-9]{6,9}Z?_[0-9a-f]{32}", b.name)
        or path != path.resolve()
    ):
        raise ValueError("Expected the original personal Run 2a ticket path")
    return b


def bootstrap(path, claim):
    """Load private control only from the pinned literal file, ignoring import caches and .pth files."""
    global c
    if (
        os.name != "nt"
        or sys.flags.isolated != 1
        or not sys.flags.no_site
        or not sys.dont_write_bytecode
    ):
        raise ValueError(
            "Run 2a requires its isolated, bytecode-disabled, no-site Windows interpreter"
        )
    ticket_location(path)
    # The personal owner holds ticket, supervisor and control source handles before dispatch.
    data = path.read_bytes()
    if (
        not re.fullmatch("[a-f0-9]{64}", claim)
        or hashlib.sha256(data).hexdigest() != claim
    ):
        raise ValueError("Original owner ticket digest differs")
    pins = json.loads(data)["source_pins"]
    for name in ("hysys_run2a_supervisor.py", "hysys_run2a_control.py"):
        original = SCRIPTS / name
        if (
            original != original.resolve()
            or hashlib.sha256(original.read_bytes()).hexdigest()
            != pins["tools/hysys_probes/" + name]
        ):
            raise ValueError("Private bootstrap source differs")
    if Path(__file__).absolute() != SCRIPTS / "hysys_run2a_supervisor.py":
        raise ValueError("Wrong private host source")
    path = SCRIPTS / "hysys_run2a_control.py"
    spec = importlib.util.spec_from_file_location("run2a_private_control", path)
    c = importlib.util.module_from_spec(spec)
    body = path.read_bytes()
    if (
        hashlib.sha256(body).hexdigest()
        != pins["tools/hysys_probes/hysys_run2a_control.py"]
    ):
        raise ValueError("Control bootstrap bytes changed")
    exec(compile(body, str(path), "exec", dont_inherit=True), c.__dict__)


def read_owner(path, expected=None):
    with c.read_handle(path, owner_created=True) as stream:
        before = c.identity(stream)
        data = stream.read()
        c.need(before == c.identity(stream), "Owner file changed while read")
    if expected is not None:
        c.need(c.sha(data) == expected, f"Owner file digest differs {path}")
    return c.parse(data)


def verify_ticket(path, claim, native):
    b = ticket_location(path)
    t = read_owner(path, claim)
    c.need(
        set(t) == TICKET_FIELDS and t["protocol"] == PROTOCOL,
        "Wrong owner ticket fields or protocol",
    )
    uid = UUID(t["registration_uuid"])
    c.need(
        str(uid) == t["registration_uuid"]
        and uid.version == 4
        and b.name.endswith("_" + uid.hex),
        "Not this registered batch",
    )
    c.need(
        Path(t["root"]) == ROOT
        and Path(t["attempt_dir"]) == b
        and Path(t["marker_path"]) == MARKER,
        "Wrong checkout, attempt or original marker path",
    )
    c.need(
        c.digest_string(t["release_sha256"])
        and c.digest_string(t["reservation_sha256"]),
        "Missing signed release/reservation",
    )
    c.need(
        re.fullmatch(r"\d{8}T\d{6}Z-[0-9a-f]{6}", t["d1_run_id"]),
        "Invalid one-use D1 run ID",
    )
    c.need(
        type(t["owner_pid"]) is int
        and type(t["owner_birth"]) is int
        and t["owner_pid"] > 0
        and t["owner_birth"] > 0,
        "Invalid owner process",
    )
    owner_image = Path(t["owner_image"])
    expected_shell = (
        Path(os.environ["SystemRoot"])
        / "System32/WindowsPowerShell/v1.0/powershell.exe"
    )
    from_program_files = (
        owner_image.is_relative_to(Path(os.environ["ProgramFiles"]))
        and owner_image.name.lower() == "pwsh.exe"
    )
    c.need(
        (owner_image == expected_shell or from_program_files)
        and owner_image == owner_image.resolve()
        and Path(t["python_image"]) == BASE_PYTHON,
        "Unexpected personal shell or Python image",
    )
    aspen = Path(t["aspen_image"])
    c.need(
        aspen == ASPEN and c.safe(aspen) == aspen, "Invalid expected simulator image"
    )
    freq = native.clock("QueryPerformanceFrequency")
    stamp = native.clock("QueryPerformanceCounter")
    c.need(
        type(t["qpc_frequency"]) is int
        and t["qpc_frequency"] == freq
        and type(t["origin_qpc"]) is int
        and 0 < t["origin_qpc"] <= stamp,
        "Foreign performance clock",
    )
    origin = t["origin_qpc"] / freq
    # Reject a changed clock domain, including a differently based Python monotonic implementation.
    c.need(
        abs(time.monotonic() - stamp / freq) < 2, "Python clock differs from owner QPC"
    )
    utc = datetime.fromisoformat(t["origin_utc"].replace("Z", "+00:00"))
    c.need(
        utc.utcoffset() is not None
        and abs(
            (datetime.now(timezone.utc) - utc).total_seconds()
            - (time.monotonic() - origin)
        )
        < 10,
        "Inconsistent original UTC and monotonic origin",
    )
    identity = dict(
        protocol=PROTOCOL,
        registration_uuid=str(uid),
        attempt_dir=str(b),
        release_sha256=t["release_sha256"],
    )
    c.need(
        c.same(
            read_owner(RUNS / "x2_run2a_reservation.json", t["reservation_sha256"]),
            identity,
        ),
        "Foreign, replaced or reused reservation",
    )
    c.need(
        c.same(read_owner(MARKER), {**identity, "claim_sha256": claim})
        and not c.safe(LOCAL_MARKER).exists(),
        "Wrong or conflicting host marker",
    )
    c.need(
        isinstance(t["source_pins"], dict) and t["source_pins"], "Missing source pins"
    )
    for relative, digest in t["source_pins"].items():
        rel = Path(relative)
        c.need(
            isinstance(relative, str)
            and not rel.is_absolute()
            and not rel.drive
            and rel.as_posix() == relative
            and ".." not in rel.parts
            and c.digest_string(digest)
            and rel.parts[0]
            in {"tools", "sketch2sim", "logs", "tests", "runs", "docs"},
            "Invalid project source pin",
        )
        c.safe(ROOT / rel)
    return t, origin


class ProjectSources(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    """Import project Python from original source handles. Never execute a repository .pyc."""

    def __init__(self, custody, pins):
        self.custody, self.pins = custody, pins
        self.paths = {}

    def find_spec(self, fullname, path, target=None):
        if fullname.split(".", 1)[0] not in {"sketch2sim", "tools"}:
            return None
        relative = Path(*fullname.split("."))
        directory = ROOT / relative
        if directory.is_dir() and not (directory / "__init__.py").exists():
            spec = importlib.machinery.ModuleSpec(fullname, None, is_package=True)
            spec.submodule_search_locations = [str(c.safe(directory))]
            return spec
        candidate = (
            directory / "__init__.py"
            if directory.is_dir()
            else directory.with_suffix(".py")
        )
        relative = candidate.relative_to(ROOT).as_posix()
        c.need(
            relative in self.pins,
            f"Project import outside the frozen executable release {relative}",
        )
        self.custody.hold(candidate, digest=self.pins[relative])
        self.paths[fullname] = candidate
        return importlib.util.spec_from_file_location(
            fullname,
            candidate,
            loader=self,
            submodule_search_locations=[str(directory)] if directory.is_dir() else None,
        )

    def create_module(self, spec):
        return None

    def exec_module(self, module):
        path = self.paths[module.__name__]
        exec(
            compile(self.custody.bytes(path), str(path), "exec", dont_inherit=True),
            module.__dict__,
        )


def install_sources(stack, custody, ticket):
    for rel, digest in ticket["source_pins"].items():
        custody.hold(ROOT / rel, digest=digest)
    site = VENV / "Lib/site-packages"
    for path in (
        site,
        site / "win32",
        site / "win32/lib",
        site / "Pythonwin",
        site / "pywin32_system32",
    ):
        if path.is_dir():
            sys.path.append(str(c.safe(path)))
    for path in (
        site / "pywin32_system32",
        site / "numpy.libs",
        site / "scipy.libs",
        site / "torch/lib",
    ):
        if path.is_dir():
            stack.enter_context(os.add_dll_directory(str(c.safe(path))))
    finder = ProjectSources(custody, ticket["source_pins"])
    sys.meta_path.insert(0, finder)
    stack.callback(sys.meta_path.remove, finder)


def donors(science):
    return {
        "manifest": ROOT
        / "logs/codex_work/reviews/x72_full_cs4_inputs/spec_manifest_candidate.json",
        "variables": ROOT
        / "logs/codex_work/reviews/x72_full_cs4_inputs/variables_candidate.json",
        "register": ROOT
        / "logs/codex_work/reviews/cs4_qualification_register/modelling_register.json",
        "registry": ROOT / "sketch2sim/optim/hysys/hysys_com_facts.json",
        "workbook": ROOT / "sketch2sim/optim/settings/optim_settings.xlsx",
        "reference": ROOT / "runs/m1_cs4/run6/probe16_reference.json",
    }


def issue_materials(science, custody, d1_id, guard):
    """Issue to a fresh study only, from the locked exact input bytes; partial output is evidence."""
    p = science.material_paths()
    study = c.safe(science.STUDY)
    attempt = c.safe(study / "run2a")
    copy = c.safe(attempt / "d0_copy.hsc")
    sources = donors(science)
    c.need(
        not attempt.exists()
        and not c.safe(study / "d1" / d1_id).exists()
        and all(not c.safe(p[k]).exists() for k in sources),
        "Prospective study or Run 2a outputs already occupied",
    )
    rows = {}
    for key, path in p.items():
        guard()
        custody.hold(sources.get(key, path), digest=science.PINS[key])
    guard()
    study.mkdir(parents=True, exist_ok=True)
    guard()
    attempt.mkdir(exist_ok=False)
    guard()
    (attempt / "materials").mkdir(exist_ok=False)
    for key, source in sources.items():
        guard()
        data = custody.bytes(source)
        guard()
        c.publish(p[key], data, guard)
    guard()
    data = custody.bytes(p["case"])
    guard()
    c.publish(copy, data, guard)
    for key, path in p.items():
        guard()
        rows[key] = custody.hold(path, digest=science.PINS[key])
    private_copy = custody.hold(copy, digest=science.PINS["case"])
    c.need(
        (private_copy["device"], private_copy["file_id"])
        != (rows["case"]["device"], rows["case"]["file_id"]),
        "D0 copy aliased",
    )
    guard()
    return rows, {k: v for k, v in private_copy.items() if k != "path"}


class Host:
    def __init__(self, path, claim, ticket, origin, native, stack):
        self.path, self.claim, self.t, self.b = path, claim, ticket, path.parent
        self.bind = {
            "registration_uuid": ticket["registration_uuid"],
            "claim_sha256": claim,
        }
        self.native, self.stack, self.origin = native, stack, origin
        self.holds = c.Custody()
        self.stack.callback(self.holds.close)
        self.owner = self.job = None
        self.roles = {}
        self.children = {}
        self.diagnostics = {}
        self.records = {}
        self.journals = {}
        self.received = set()
        self.witness = set()
        self.error_detail = []
        self.session_exit = False
        self.science = self.clock = None
        self.job_name = "Local\\S2SRun2a_" + UUID(ticket["registration_uuid"]).hex
        self.stop = self.b / "owner_stop.json"
        self.now, self.sleep = time.monotonic, time.sleep
        self.first_failure = None
        self.failure_ceiling = origin + 10272
        self.owner_stop = self.g1_timeout = None
        self.supervisor_identity = None
        self.owner_witness = None

    def retain(self, handle):
        self.stack.callback(self.native.call, "CloseHandle", handle)
        return handle

    def fail_at(self, observed=None, cutoff=None):
        now = self.now()
        if observed is not None:
            c.need(
                type(observed) in (float, int)
                and math.isfinite(observed)
                and self.origin <= observed <= now,
                "Unusable original failure timestamp",
            )
        if self.clock is None:
            stamp = min(
                now, self.origin + 155, observed if observed is not None else now
            )
        else:
            stamp, _ = self.clock.fail(observed)
        self.first_failure = min(
            self.first_failure if self.first_failure is not None else stamp, stamp
        )
        self.failure_ceiling = min(
            self.failure_ceiling,
            self.first_failure + 250,
            cutoff if cutoff is not None else self.failure_ceiling,
        )

    def peer_stop(self):
        """A stop is one immutable receipt from the original retained personal process."""
        if self.owner_stop is not None:
            return True
        if not c.safe(self.stop).exists():
            return False
        row = c.parse(self.holds.bytes(self.stop))
        c.need(
            isinstance(row, dict)
            and set(row)
            == set(self.bind)
            | {
                "protocol",
                "registration_sha256",
                "owner_pid",
                "owner_birth",
                "first_failure_monotonic",
                "cutoff",
                "reason",
            },
            "Invalid personal owner stop fields",
        )
        c.need(
            row["protocol"] == PROTOCOL
            and all(c.same(row[k], v) for k, v in self.bind.items()),
            "Foreign personal owner stop registration",
        )
        # The image was read from this same handle while the direct parent was alive.
        # QueryFullProcessImageName can fail on Windows after that process signals.
        c.need(
            self.owner_witness is not None and self.owner_witness[0] == self.owner,
            "The original retained personal owner handle is missing",
        )
        pid, born, image = self.owner_witness[1]
        c.need(
            c.same([row["owner_pid"], row["owner_birth"]], [pid, born])
            and c.same([pid, born], [self.t["owner_pid"], self.t["owner_birth"]])
            and image == Path(self.t["owner_image"]),
            "Personal owner stop process differs",
        )
        reg = row["registration_sha256"]
        c.need(
            (reg is None and not c.safe(self.b / "owner_admitted.json").exists())
            or (c.digest_string(reg) and reg == getattr(self, "registration", None)),
            "Foreign personal owner stop registration digest",
        )
        now = self.now()
        first, cutoff, reason = (
            row["first_failure_monotonic"],
            row["cutoff"],
            row["reason"],
        )
        c.need(
            isinstance(reason, dict)
            and set(reason) == {"id", "operation", "message", "observed_monotonic"}
            and all(
                isinstance(reason[k], str) and reason[k].strip()
                for k in ("id", "operation", "message")
            ),
            "Personal owner stop lacks its original cause",
        )
        when = reason["observed_monotonic"]
        c.need(
            all(
                type(t) in (float, int) and math.isfinite(t)
                for t in (first, cutoff, when)
            )
            and self.origin <= first <= when <= now
            and first < cutoff <= min(self.origin + 10272, first + 250),
            "Invalid original owner stop clocks",
        )
        self.fail_at(first, cutoff)
        self.owner_stop = row
        return True

    def check(self, extra=None):
        if self.clock is None:
            c.need(
                self.origin <= self.now() < self.origin + 155,
                "Private preflight expired",
            )
        else:
            self.clock.check(extra)
        owner_ended = self.native.exit(self.owner) is not None
        if self.peer_stop():
            raise c.Refused(
                "Personal owner stopped: " + self.owner_stop["reason"]["message"]
            )
        c.need(not owner_ended, "Personal owner stopped or disappeared")
        # The retained-process wait and stop pathname/read above can both block.
        if self.clock is None:
            now = self.now()
            c.need(self.origin <= now < self.origin + 155, "Private preflight expired")
            return now
        return self.clock.check(extra)

    def write(self, name, value):
        return c.document(self.b / name, value, self.check)

    def await_ack(self, filename, expected, extra=None):
        while True:
            self.check(extra)
            path = c.safe(self.b / filename)
            if path.exists():
                try:
                    actual = read_owner(path)
                except PermissionError as error:
                    if getattr(error, "winerror", None) not in (32, 33):
                        raise
                else:
                    c.need(
                        c.same(actual, expected),
                        f"Incorrect personal acknowledgement {filename}",
                    )
                    self.holds.hold(path)
                    self.check(extra)
                    return
            time.sleep(0.015)

    def witness_owner(self, direct_parent):
        identity = self.native.metadata(self.owner)
        c.need(
            self.owner_witness is None
            and identity
            == (direct_parent, self.t["owner_birth"], Path(self.t["owner_image"]))
            and direct_parent == self.t["owner_pid"]
            and self.native.exit(self.owner) is None,
            "Missing live personal direct parent",
        )
        self.owner_witness = (self.owner, identity)

    def start(self):
        self.owner = self.retain(
            self.native.open(self.t["owner_pid"], self.native.LOOK | self.native.DUP)
        )
        self.witness_owner(os.getppid())
        own = self.native.k.GetCurrentProcess()
        pid, born, image = self.native.metadata(own)
        c.need(
            image == BASE_PYTHON and pid == os.getpid(),
            "Wrong physical supervisor interpreter",
        )
        self.supervisor_identity = (pid, born)
        self.check()
        job = self.retain(self.native.job(self.job_name))
        self.job = job
        c.need(
            not self.native.member(own, job)
            and not self.native.member(self.owner, job),
            "Private work job includes a host",
        )
        self.check()
        self.journals["stages"] = c.Journal(self.b / "stages.jsonl")
        self.stack.callback(self.journals["stages"].close)

        def event(kind, name, start, cutoff, observed):
            self.journals["stages"].write(
                {
                    **self.bind,
                    "event": kind,
                    "stage": name,
                    "started": start,
                    "cutoff": cutoff,
                    "observed": observed,
                }
            )

        self.clock = c.Stages(self.origin, time.monotonic, event)
        self.check()
        registration = {
            **self.bind,
            "protocol": PROTOCOL,
            "slot": "supervisor",
            "seq": 0,
            "pid": pid,
            "birth_filetime": born,
            "image": str(image),
            "job_name": self.job_name,
        }
        self.registration = self.write("registration.json", registration)
        self.holds.hold(self.b / "registration.json", digest=self.registration)
        self.await_ack(
            "owner_admitted.json",
            {**self.bind, "registration_sha256": self.registration},
        )
        install_sources(self.stack, self.holds, self.t)
        from tools.hysys_probes import hysys_cs4_run2a_qualification as science

        c.need(
            science.ROOT == ROOT
            and science.PROFILE == PROFILE
            and science.STAGE_SECONDS == c.TOP
            and science.SUBSTAGE_SECONDS == c.INNER,
            "Scientific stage or material profile differs",
        )
        self.science = science
        self.check()
        for name in ("science", "lifecycle", "session"):
            self.check()
            self.journals[name] = c.Journal(self.b / (name + ".jsonl"))
            self.stack.callback(self.journals[name].close)

    def actual_process(
        self, slot, handle, expected_pid, expected_birth, expected_path, member
    ):
        self.check()
        c.need(
            slot not in self.roles and SLOTS[slot] == 1 + len(self.roles),
            f"Invalid process slot {slot}",
        )
        pid, birth, image = self.native.metadata(handle)
        c.need(
            (pid, birth, image) == (expected_pid, expected_birth, expected_path)
            and pid
            not in {
                os.getpid(),
                self.t["owner_pid"],
                *(a[1] for a in self.roles.values()),
            }
            and self.native.exit(handle) is None
            and self.native.member(handle, self.job) == member,
            f"Unverified {slot} identity, image, membership or liveness",
        )
        self.check()
        duplicate = self.native.duplicate(handle, self.owner)
        row = {
            **self.bind,
            "seq": SLOTS[slot],
            "slot": slot,
            "pid": pid,
            "birth_filetime": birth,
            "image": str(image),
            "owner_handle": duplicate,
            "job_member": member,
            "job_name": self.job_name,
        }
        digest = self.write(slot + "_handoff.json", row)
        self.holds.hold(self.b / (slot + "_handoff.json"), digest=digest)
        self.await_ack(
            slot + "_preflight.json",
            {**self.bind, "seq": SLOTS[slot], "slot": slot, "handoff_sha256": digest},
        )
        c.need(
            self.native.exit(handle) is None, f"{slot} exited during its live handoff"
        )
        self.check()
        self.roles[slot] = (handle, pid, birth)

    def generation(self, registration, pid, birth):
        c.need(
            registration == self.bind["registration_uuid"],
            "Foreign native registration",
        )
        if "generation_1" not in self.roles:
            c.need(
                self.clock.stack
                and self.clock.stack[-1][0] == "start"
                and "activation" in self.witness,
                "Unscheduled generation acquisition",
            )
            handle = self.retain(
                self.native.open(pid, self.native.LOOK | self.native.TERMINATE)
            )
            self.actual_process(
                "generation_1", handle, pid, birth, Path(self.t["aspen_image"]), False
            )
        handle, original_pid, original_birth = self.roles["generation_1"]
        c.need(
            (pid, birth) == (original_pid, original_birth)
            and self.native.exit(handle) is None,
            "Native generation was replaced or terminated",
        )
        return True

    def on_record(self, event, value):
        self.journals["lifecycle"].write([event, value])
        study = self.science.STUDY
        if event == "producer_report":
            files = value["report"]["d1_outputs"]
            c.need(set(files) == set(OUTPUTS), "Wrong D1 artifacts in handoff")
            for name in OUTPUTS:
                self.holds.hold(
                    study / "d1" / self.t["d1_run_id"] / name, expected=files[name]
                )
        elif event == "saved_copy":
            expected = study / "run2a/persistence/reopen_check.hsc"
            c.need(Path(value["copy_path"]) == expected, "Foreign reopened case")
            self.holds.hold(expected, expected=value["copy"])
        elif event == "g1_quit_returned":
            handle, pid, birth = self.roles["generation_1"]
            c.need(
                self.session_exit
                and value == [pid, birth]
                and self.native.exit(handle) is not None,
                "Native exit or quit terminal is missing",
            )
            self.witness.add("native_gone")
        elif event == "worker_error":
            self.error_detail.append(value)

    def on_session(self, event, value):
        if event == "start_timeout":
            self.observe_g1_timeout(value)
            raise c.Refused(
                "G1 native startup timed out while ownership remained unverified"
            )
        self.journals["session"].write([event, value])
        if event == "start":
            self.generation(
                self.bind["registration_uuid"], value["pid"], value["started"]
            )
        if event == "exit":
            handle, pid, birth = self.roles["generation_1"]
            c.need(
                value.get("pid") == pid
                and value.get("started", birth) == birth
                and value.get("error") is None
                and value.get("quit") is True
                and value.get("killed") is False,
                "G1 exit lacks an orderly quit",
            )
            while self.native.exit(handle) is None:
                self.check()
                time.sleep(0.015)
            self.session_exit = True

    def alarm_record(self, stage, error, secondary):
        if self.supervisor_identity is None:
            pid, birth, _ = self.native.metadata(self.native.k.GetCurrentProcess())
            self.supervisor_identity = (pid, birth)
        return {
            "protocol": PROTOCOL,
            **self.bind,
            "registration_sha256": getattr(self, "registration", None),
            "pid": self.supervisor_identity[0],
            "birth_filetime": self.supervisor_identity[1],
            "stage": stage,
            "first_failure_monotonic": self.first_failure,
            "emergency_cutoff": self.failure_ceiling,
            "error": error,
            "secondary_failures": list(secondary),
        }

    def observe_g1_timeout(self, row):
        """Accept the original G1 timer from the registered actor even if DispatchEx never returns."""
        c.need(
            self.g1_timeout is None
            and "worker" in self.received
            and "activation" in self.witness
            and self.clock is not None
            and self.clock.stack
            and self.clock.stack[0][0] == "start"
            and "generation_1" not in self.roles,
            "Foreign or duplicate G1 startup timeout",
        )
        begun, due, observed = (
            row[k] for k in ("dispatch_begun", "dispatch_cutoff", "timeout_observed")
        )
        stage_start = self.clock.stack[0][1]
        now = self.now()
        c.need(
            all(
                type(x) in (int, float) and math.isfinite(x)
                for x in (begun, due, observed, row["seconds"], row["elapsed_s"])
            )
            and stage_start <= begun < due <= observed <= now
            and row["seconds"] == 300
            and due == begun + 300
            and row["elapsed_s"] >= 299.999
            and row["pid"] is None
            and row["killed"] is False
            and isinstance(row.get("ownership_refusal"), str)
            and row["ownership_refusal"]
            and isinstance(row.get("host_follow_up"), str)
            and row["host_follow_up"],
            "Invalid signed G1 start timer evidence",
        )
        self.fail_at(due)
        self.g1_timeout = row
        detail = {
            "type": "G1StartTimeout",
            "summary": row["ownership_refusal"],
            "g1_start_timeout": row,
            "worker_pid": self.roles["worker"][1],
            "worker_birth": self.roles["worker"][2],
        }
        self.error_detail.append(detail)
        # Relay the original observation before either stderr or the scientific thread can block.
        c.document(
            self.b / "g1_start_timeout.json", self.alarm_record("start", detail, [])
        )
        self.journals["session"].write(["start_timeout", row])

    def admitted(self, role):
        pid = self.roles[role][1]
        return dict(
            role=role,
            profile=PROFILE,
            registration_uuid=self.bind["registration_uuid"],
            d1_run_id=self.t["d1_run_id"],
            actor_pid=pid,
            supervisor_pid=os.getpid(),
            worker_pid=self.roles["worker"][1],
            main_cutoff=self.clock.main,
            materials=self.materials,
            producer_copy=self.copy,
            full_study_register_sha256=self.science.PINS["register"],
        )

    def call(self, role, op, args):
        self.check()
        uid = self.bind["registration_uuid"]
        if op == "admit":
            c.need(
                role not in self.received and args == [role],
                "Incorrect or repeated role admission",
            )
            if role == "worker":
                self.clock.leave("preflight")
                self.clock.register("route_a_custody", self.clock.last)
                self.materials, self.copy = issue_materials(
                    self.science, self.holds, self.t["d1_run_id"], self.check
                )
            self.received.add(role)
            return self.admitted(role)
        c.need(role in self.received, "No private role admission")
        if op == "check":
            c.need(args == [uid, role], "Foreign private lease")
            return True
        if op == "enter":
            name, handoff = args
            c.need(
                (role == "postflight") == (name == "postflight"), "Wrong stage owner"
            )
            if name in ("route_a_custody", "postflight"):
                self.check(handoff)
                c.need(
                    self.clock.stack
                    and self.clock.stack[-1][0] == name
                    and name not in self.witness,
                    "Incorrect or repeated original host window",
                )
                self.witness.add(name)
                return self.clock.limit
            return self.clock.register(name, handoff)
        if op == "leave":
            (name,) = args
            c.need(
                (role == "postflight") == (name == "postflight"), "Wrong stage owner"
            )
            if name == "postflight":
                c.need(
                    "postflight" in self.witness
                    and "reader_replayed" not in self.witness,
                    "Unmatched postflight leave",
                )
                self.witness.add("reader_replayed")
            else:
                self.clock.leave(name)
            return None
        if op == "ended":
            c.need(
                role == "postflight" and "native_gone" in self.witness,
                "No independently recorded native exit",
            )
            h, pid, born = self.roles["generation_1"]
            return args == [uid, pid, born] and self.native.exit(h) is not None
        if op == "census":
            where, row = args
            c.need(
                (role, where) in {("worker", "activation"), ("postflight", "final")}
                and where not in self.witness,
                "Reused or foreign process census",
            )
            digest = self.write(where + "_census.json", {**self.bind, **row})
            self.holds.hold(self.b / (where + "_census.json"), digest=digest)
            c.need(
                row["may_start"] is True
                and row["error"] is None
                and row["running"] == []
                and row["unreadable"] == []
                and row["listed"] == row["ended"],
                "Uncertain or running Aspen census",
            )
            self.witness.add(where)
            return True
        if op == "result":
            c.need(
                role not in self.records
                and len(args) == 1
                and isinstance(args[0], dict),
                "Duplicate or invalid result",
            )
            result = args[0]
            if role == "postflight":
                c.need(
                    "reader_replayed" in self.witness
                    and result.get("scientific_result") == "qualified"
                    and "final" in self.witness
                    and c.digest_string(result.get("registered_plan_sha256"))
                    and result.get("registration_uuid") == uid
                    and result.get("profile") == PROFILE
                    and result.get("d1_run_id") == self.t["d1_run_id"]
                    and type(result.get("paid_evaluations")) is int
                    and result["paid_evaluations"] == 0,
                    "Unqualified independent scientific replay",
                )
            else:
                c.need(
                    self.clock.top[-1] == "quit"
                    and not self.clock.stack
                    and "native_gone" in self.witness,
                    "Untimely worker package or missing native terminal",
                )
            path = self.b / (
                "worker_package.json" if role == "worker" else "audit.json"
            )
            digest = self.write(path.name, result)
            self.holds.hold(path, digest=digest)
            self.records[role] = digest
            return True
        c.need(role == "worker", "Postflight attempted a scientific worker operation")
        if op == "generation":
            return self.generation(*args)
        if op == "kill_own":
            pid, birth = args
            h, known, begun = self.roles.get("generation_1", (None, None, None))
            c.need(
                h is not None and (pid, birth) == (known, begun),
                "No proven native generation to end",
            )
            if self.native.exit(h) is None:
                self.check()
                self.native.call("TerminateProcess", h, 27)
                self.check()
            return True
        name, value = args
        c.need(isinstance(name, str), "Invalid worker event")
        if op == "science":
            self.journals["science"].write([name, value])
        elif op == "record":
            self.on_record(name, value)
        elif op == "session":
            self.on_session(name, value)
        else:
            raise c.Refused("Unknown private method " + op)
        return None

    def spawn(self, role):
        """Actor cannot import science, create a session or issue materials until the exact handoff is acknowledged."""
        self.check()
        args = [
            str(VENV / "Scripts/python.exe"),
            "-I",
            "-B",
            "-S",
            str(SCRIPTS / "hysys_run2a_supervisor.py"),
            "actor",
            str(self.path),
            self.claim,
            role,
        ]
        env = {**os.environ, "__PYVENV_LAUNCHER__": str(VENV / "Scripts/python.exe")}
        dest = c.safe(self.b / (role + "_stderr.txt"))
        self.check()
        diagnostic = dest.open("xb")
        self.stack.callback(diagnostic.close)
        self.diagnostics[role] = diagnostic
        self.check()
        p = subprocess.Popen(
            args,
            executable=str(BASE_PYTHON),
            cwd=ROOT,
            env=env,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=diagnostic,
            bufsize=65536,
            close_fds=True,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        # Popen owns the original process handle. Retain it for the whole attempt, also on a failed live transfer.
        self.children[role] = p
        self.stack.callback(p.stdin.close)
        self.stack.callback(p.stdout.close)
        h = int(p._handle)
        pid, birth, image = self.native.metadata(h)
        c.need(
            pid == p.pid and image == BASE_PYTHON and self.native.exit(h) is None,
            "Wrong new private child",
        )
        self.check()
        self.native.call("AssignProcessToJobObject", self.job, h)
        self.actual_process(role, h, p.pid, birth, BASE_PYTHON, True)
        token = secrets.token_hex(32)
        binding = {
            "registration_uuid": self.t["registration_uuid"],
            "pid": p.pid,
            "role": role,
            "cookie": token,
        }
        state = {
            "pipe": p,
            "binding": binding,
            "n": 0,
            "messages": queue.Queue(2),
            "closed": False,
            "pending": None,
        }
        self.transport = state
        threading.Thread(
            target=read_frames, args=(p.stdout, state["messages"]), daemon=True
        ).start()
        self.check()
        p.stdin.write(
            c.raw(
                {
                    **binding,
                    "supervisor_pid": os.getpid(),
                    "registration_sha256": self.registration,
                }
            )
            + b"\n"
        )
        p.stdin.flush()
        self.check()
        return state

    def service(self, role):
        state = self.spawn(role)
        p = state["pipe"]
        while not state["closed"]:
            self.check()
            try:
                item = state["messages"].get(
                    timeout=min(0.05, max(0.001, self.clock.limit - time.monotonic()))
                )
            except queue.Empty:
                continue
            if isinstance(item, BaseException):
                raise item
            if item is None:
                state["closed"] = True
                break
            op, args = request(state, item)
            state["pending"] = (op, args)
            if (
                role == "worker"
                and op == "session"
                and len(args) == 2
                and args[0] == "start_timeout"
            ):
                self.observe_g1_timeout(args[1])
                respond(state, True, None)
                raise c.Refused(
                    "G1 native startup timed out while ownership remained unverified"
                )
            if op in ("child_fault", "child_error"):
                self.error_detail.append(args)
                self.fail_at(args[0]["observed"])
                raise c.Refused(
                    "Private "
                    + role
                    + " reported "
                    + str(args[0].get("summary", "an error"))
                )
            if (
                op == "record"
                and role == "worker"
                and args
                and args[0] == "worker_error"
            ):
                self.fail_at()
                self.on_record(*args)
                respond(state, True, None)
                raise c.Refused("Worker recorded its original scientific error")
            value = self.call(role, op, args)
            self.check()
            respond(state, True, value)
        while (code := self.native.exit(int(p._handle))) is None:
            self.check()
            time.sleep(0.015)
        self.check()
        c.need(
            code == 0 and role in self.records and p.poll() == code,
            f"Private {role} failed or omitted its result (exit {code})",
        )
        return code

    def run(self):
        self.start()
        worker_code = self.service("worker")
        for name in ("lifecycle", "science", "session"):
            self.journals[name].close()
            self.holds.hold(self.b / (name + ".jsonl"))
        saved = self.b / "worker_package.json"
        package = c.parse(self.holds.bytes(saved))
        plan = package["producer"]["route_a_custody"]["registered_plan_sha256"]
        c.need(
            c.digest_string(plan)
            and package["qualification"]["reopened"]["route_a_custody"][
                "registered_plan_sha256"
            ]
            == plan,
            "Different or missing registered D1 plan across endpoints",
        )
        self.check()
        post_end = self.clock.register("postflight", self.clock.last)
        post_start = self.clock.stack[-1][1]
        reader_code = self.service("postflight")
        generation_exit = self.native.exit(self.roles["generation_1"][0])
        c.need(
            generation_exit == 0
            and self.session_exit
            and "native_gone" in self.witness,
            "Native exit not clean",
        )
        c.need(
            c.parse(self.holds.bytes(self.b / "audit.json"))["registered_plan_sha256"]
            == plan,
            "Independent reader computed a different D1 plan",
        )
        while self.native.active(self.job) != 0:
            self.check()
            time.sleep(0.015)
        self.clock.leave("postflight")
        self.journals["stages"].close()
        self.holds.hold(self.b / "stages.jsonl")
        for role in ("worker", "postflight"):
            # Close parent diagnostic writer before acquiring read-only custody.
            self.diagnostics[role].close()
            self.holds.hold(self.b / (role + "_stderr.txt"))
        self.check()
        finish = {
            "protocol": PROTOCOL,
            **self.bind,
            "registration_sha256": self.registration,
            "mode": "ordinary",
            "result": {"exit_code": 0, "purpose_met": True},
            "observed_worker_exit": worker_code,
            "observed_reader_exit": reader_code,
            "generation_exit": generation_exit,
            "job_active": 0,
            "postflight_started": post_start,
            "postflight_cutoff": post_end,
            "finished_monotonic": time.monotonic(),
            "files": sorted(
                self.holds.rows.values(), key=lambda row: row["path"].lower()
            ),
        }
        digest = self.write("private_finish.json", finish)
        self.holds.hold(self.b / "private_finish.json", digest=digest)
        self.await_ack(
            "custody_preflight.json", {**self.bind, "finish_sha256": digest}, post_end
        )
        self.check(post_end)
        return 0

    def emergency(self, cause, *, observed=None):
        """Re-read an earlier peer clock throughout cleanup. Only observed original handles can be controlled."""
        if observed is None:
            observed = self.now()
        self.fail_at(observed)
        stage = (
            (self.clock.stack[-1][0] if self.clock.stack else self.clock.top[-1])
            if self.clock
            else "preflight"
        )
        failures = []
        recorded = set()
        invalid_stop = False
        state = getattr(self, "transport", None)
        native_handle = self.roles.get("generation_1", (None,))[0]
        detail = first_error(cause, observed)
        detail["child_evidence"] = self.error_detail

        def failure(operation, error):
            key = (operation, str(error))
            if key not in recorded:
                recorded.add(key)
                item = {"operation": operation, "error": str(error)}
                if isinstance(error, BaseException):
                    item["traceback"] = "".join(traceback.format_exception(error))
                failures.append(item)

        def observe(operation, action):
            try:
                return action()
            except BaseException as error:
                failure(operation, error)
                return None

        def refresh():
            nonlocal invalid_stop
            if self.owner_stop is None and not invalid_stop:
                try:
                    self.peer_stop()
                except (PermissionError, FileNotFoundError) as error:
                    # A just-created owner control may still have its exclusive writer.
                    if getattr(error, "winerror", None) not in (2, 32, 33):
                        failure("owner stop observation", error)
                        invalid_stop = True
                except BaseException as error:
                    failure("owner stop observation", error)
                    invalid_stop = True

        def within(period):
            refresh()
            return self.now() < min(self.failure_ceiling, self.first_failure + period)

        def status(handle):
            return self.native.exit(handle)

        def pump(wait=0.0):
            if state is None or state["closed"]:
                return False
            try:
                item = (
                    state["messages"].get(timeout=wait)
                    if wait
                    else state["messages"].get_nowait()
                )
            except queue.Empty:
                return False
            if item is None or isinstance(item, BaseException):
                if isinstance(item, BaseException):
                    failure("emergency private frame", item)
                state["closed"] = True
                return False
            op, args = request(state, item)
            state["pending"] = (op, args)
            allowed, value = False, "Original private run stopped"
            if (
                op == "session"
                and len(args) == 2
                and args[0] == "start_timeout"
                and state["binding"]["role"] == "worker"
            ):
                self.observe_g1_timeout(args[1])
                allowed, value = True, None
            elif op == "child_fault":
                self.fail_at(args[0]["observed"])
                self.error_detail.append(args)
                allowed, value = True, None
            elif op == "child_error":
                self.error_detail.append(args)
                self.fail_at(args[0]["observed"])
                allowed, value = (
                    True,
                    {
                        "first": self.first_failure,
                        "grace": min(self.failure_ceiling, self.first_failure + 110),
                    },
                )
            elif (
                op == "record"
                and args[0] == "worker_error"
                and state["binding"]["role"] == "worker"
            ):
                self.journals["lifecycle"].write(args)
                self.error_detail.append(args[1])
                allowed, value = True, None
            elif op == "session" and state["binding"]["role"] == "worker":
                self.journals["session"].write(args)
                allowed, value = True, None
            elif (
                op == "emergency_lease"
                and native_handle is not None
                and state["binding"]["role"] == "worker"
            ):
                _, pid, birth = self.roles["generation_1"]
                allowed = (
                    args == [pid, birth]
                    and within(110)
                    and status(native_handle) is None
                    and within(110)
                )
                value = (
                    min(self.failure_ceiling, self.first_failure + 110)
                    if allowed
                    else "No time or proven live generation"
                )
            if op == "child_error":
                if within(110):
                    value = {
                        "first": self.first_failure,
                        "grace": min(self.failure_ceiling, self.first_failure + 110),
                    }
                else:
                    allowed, value = False, "Original emergency grace has ended"
            if op == "emergency_lease" and allowed:
                allowed = within(110)
                value = (
                    min(self.failure_ceiling, self.first_failure + 110)
                    if allowed
                    else "Original emergency grace has ended"
                )
            respond(state, allowed, value)
            return True

        refresh()
        observe(
            "original alarm",
            lambda: c.document(
                self.b / "alarm.json", self.alarm_record(stage, detail, failures)
            ),
        )
        if state is not None and state["pending"] is not None:
            first_op = state["pending"][0]
            grant = first_op == "child_error" and within(110)
            note = (
                {
                    "first": self.first_failure,
                    "grace": min(self.failure_ceiling, self.first_failure + 110),
                }
                if grant
                else detail["summary"]
            )
            if first_op == "child_fault":
                grant, note = True, None
            observe("revoke original worker RPC", lambda: respond(state, grant, note))
        # Service already queued timers even when the scientific STA is stuck and no native process is proven.
        for _ in range(3):
            if not observe("emergency worker evidence", lambda: pump(0.015)):
                break
        if native_handle is not None and state is not None:
            while within(110) and not state["closed"]:
                try:
                    gone = status(native_handle) is not None or not within(110)
                    if not gone:
                        gone = status(
                            int(state["pipe"]._handle)
                        ) is not None or not within(110)
                except BaseException as error:
                    failure("emergency graceful live witness", error)
                    break
                if gone:
                    break
                observe("emergency worker evidence", lambda: pump(0.015))
        # The private job is observed, never terminated wholesale. G1 may be external and unverified.
        owned = (
            [("generation_1", native_handle)] if native_handle is not None else []
        ) + [(role, int(p._handle)) for role, p in self.children.items()]
        for role, handle in owned:
            if not within(120):
                failure(role, "Original termination window expired")
                continue
            try:
                code = status(handle)
            except BaseException as error:
                failure("query " + role, error)
                continue
            if code is None and within(120):
                observe(
                    "end retained " + role,
                    lambda h=handle: self.native.call("TerminateProcess", h, 27),
                )
                if not within(120):
                    failure(role, "Termination returned after the original window")
            elif code is None:
                failure(role, "Late status cannot authorize termination")

        outcomes, job_active = {}, None
        reaped_at = None
        while within(120):
            observe("emergency worker evidence", pump)
            outcomes = {
                role: observe("reap " + role, lambda h=handle: status(h))
                for role, handle in owned
            }
            if not within(120):
                break
            if self.job is not None:
                job_active = observe(
                    "private job census", lambda: self.native.active(self.job)
                )
            else:
                # No private job was established; there is no proof of a prior child disposition.
                break
            if not within(120):
                break
            if job_active == 0 and all(code is not None for code in outcomes.values()):
                reaped_at = self.now()
                break
            self.sleep(0.015)
        if reaped_at is None:
            failure(
                "private job/reap",
                "Zero active processes and all retained exits were not observed within the original 120 seconds",
            )

        census = None
        census_at = None
        if within(240):
            census = observe(
                "private emergency census", lambda: self.native.census(ASPEN.name)
            )
            if (
                within(240)
                and census is not None
                and census.get("running") == []
                and not census.get("error")
                and census.get("unreadable", []) == []
            ):
                census_at = self.now()
            else:
                failure("private emergency census", "Unverified or late shutdown")
        else:
            failure("private emergency census", "Original census window expired")

        observe("emergency worker evidence", pump)
        refresh()
        if reaped_at is None or reaped_at >= min(
            self.failure_ceiling, self.first_failure + 120
        ):
            failure(
                "original process deadline",
                "Observed zero was missing or too late for the earliest authenticated failure",
            )
        if census_at is None or census_at >= min(
            self.failure_ceiling, self.first_failure + 240
        ):
            failure(
                "original census deadline",
                "The private host census was missing or late",
            )
        if not within(250):
            failure("terminal evidence", "Original emergency evidence window expired")
        # The signed first alarm and the bounded cleanup precede diagnostic formatting.
        summary = observe("format original private error", lambda: str(cause))
        trace = observe(
            "format original private traceback",
            lambda: "".join(traceback.format_exception(cause)),
        )
        if summary is not None:
            detail["summary"] = summary
        if trace is not None:
            detail["traceback"] = trace
        if not within(250):
            failure("terminal evidence", "Original emergency evidence window expired")
        row = {
            **self.alarm_record(stage, detail, failures),
            "retained_exits": outcomes,
            "terminal_census": census,
            "job_active": job_active,
            "observed_monotonic": self.now(),
            "owner_stop": self.owner_stop,
        }
        # The incomplete record remains available even when the OS returns late. No such late write earns code 27.
        observe(
            "failure evidence", lambda: c.document(self.b / "private_failure.json", row)
        )
        fresh = within(250)
        observe(
            "private stderr",
            lambda: print(
                f"Run 2a stopped in {stage}: {detail['summary']}\n{detail.get('traceback', '')}",
                file=sys.stderr,
                flush=True,
            ),
        )
        original = (
            row["first_failure_monotonic"],
            row["emergency_cutoff"],
            row["owner_stop"],
        )
        return (
            27
            if fresh
            and within(250)
            and not failures
            and original == (self.first_failure, self.failure_ceiling, self.owner_stop)
            else 28
        )


def read_frames(stream, channel):
    try:
        while True:
            data = stream.readline(MAX_FRAME + 1)
            if not data:
                break
            c.need(
                len(data) <= MAX_FRAME and data.endswith(b"\n"),
                "Truncated or overlong private frame",
            )
            channel.put(c.parse(data))
    except BaseException as error:
        channel.put(error)
    finally:
        channel.put(None)


def request(state, item):
    keys = set(state["binding"]) | {"n", "op", "args"}
    c.need(
        isinstance(item, dict)
        and set(item) == keys
        and all(item[k] == v for k, v in state["binding"].items())
        and type(item["n"]) is int
        and item["n"] == state["n"] + 1
        and isinstance(item["op"], str)
        and isinstance(item["args"], list),
        "Wrong process framing, role, cookie or request sequence",
    )
    state["n"] = item["n"]
    return item["op"], item["args"]


def respond(state, ok, value):
    row = {
        "cookie": state["binding"]["cookie"],
        "n": state["n"],
        "ok": ok,
        "value": value,
    }
    state["pipe"].stdin.write(c.raw(row) + b"\n")
    state["pipe"].stdin.flush()
    state["pending"] = None


def capture_census(table):
    from sketch2sim.optim.hysys import census

    row = census(table)
    return {
        "may_start": row.may_start,
        "listed": sorted(row.listed),
        "running": sorted(row.running),
        "ended": sorted(row.ended),
        "unreadable": sorted(row.unreadable),
        "error": row.error,
        "started": dict(row.started),
    }


def independent_plan(science, package, audited, guard):
    """Return the reader's actual typed D1Plan digest, across the original eight registered inputs."""
    producer = package["producer"]["route_a_custody"]["registered_plan_sha256"]
    reopened = package["qualification"]["reopened"]["route_a_custody"][
        "registered_plan_sha256"
    ]
    c.need(guard() is True, "Independent plan reader lost its original admission")
    if "registered_plan_sha256" in audited:
        observed = audited["registered_plan_sha256"]
    else:
        # Preserve the reader's independently computed value even for the science API which
        # verifies both endpoint proofs but omits the plan from its returned summary.
        with science.prepare_inputs(package["producer_context"]) as held:
            observed = science.plan_evidence.plan_sha256(held.plan)
            c.need(
                observed == held.proof["registered_plan_sha256"],
                "Independent reconstruction changed",
            )
    c.need(guard() is True, "Independent plan reader exceeded its original admission")
    c.need(
        c.digest_string(observed)
        and observed == producer == reopened == science.REGISTERED_PLAN_SHA,
        "Independent and consumed original D1 plans differ",
    )
    return observed


def registered_session(session_type, table, control, registration):
    """Transfer the generation immediately on G1's authenticated identification, before Visible or cleanup."""

    class RegisteredSession(session_type):
        def _record_start_timeout(self, begun):
            self._run2a_dispatch_begun = begun
            return super()._record_start_timeout(begun)

        def _log(self, event, **record):
            if event == "start_timeout":
                begun = self._run2a_dispatch_begun
                record.update(
                    dispatch_begun=begun,
                    dispatch_cutoff=begun + self.start_timeout_s,
                    timeout_observed=self._clock(),
                )
            return super()._log(event, **record)

        def _observe_start(self):
            seen = super()._observe_start()
            if self.own_pid is not None:
                try:
                    c.need(
                        control.generation(registration, self.own_pid, self.own_started)
                        is True,
                        "Personal and private native ownership was refused",
                    )
                except BaseException as error:
                    # G1's failed-start cleanup honours a refusal and will leave this process untouched.
                    self.own_pid = self.own_started = None
                    self._start_refusal = f"Private ownership handoff failed: {type(error).__name__}: {error}"
                    raise
            return seen

    return RegisteredSession(
        processes=table, log=lambda name, value: control.rpc("session", name, value)
    )


def actor_authority(path, ticket, claim, role, native, stack, incoming):
    b = path.parent
    c.need(
        role in {"worker", "postflight"}
        and incoming["pid"] == os.getpid()
        and incoming["role"] == role
        and incoming["registration_uuid"] == ticket["registration_uuid"]
        and incoming["supervisor_pid"] == os.getppid()
        and re.fullmatch("[a-f0-9]{64}", incoming["cookie"]),
        "Actor private pipe admission differs",
    )
    reg_hash = incoming["registration_sha256"]
    reg = read_owner(b / "registration.json", reg_hash)
    expected = {"registration_uuid": ticket["registration_uuid"], "claim_sha256": claim}
    c.need(
        reg["slot"] == "supervisor"
        and reg["protocol"] == PROTOCOL
        and reg["pid"] == os.getppid()
        and all(reg[k] == v for k, v in expected.items())
        and read_owner(b / "owner_admitted.json")
        == {**expected, "registration_sha256": reg_hash},
        "Actor cannot establish original personal or supervisor admission",
    )
    head = native.open(reg["pid"], native.LOOK)
    stack.callback(native.call, "CloseHandle", head)
    c.need(
        native.metadata(head) == (reg["pid"], reg["birth_filetime"], BASE_PYTHON)
        and native.exit(head) is None,
        "Actor supervisor identity no longer exists",
    )
    job_name = "Local\\S2SRun2a_" + UUID(ticket["registration_uuid"]).hex
    c.need(reg["job_name"] == job_name, "Foreign registration job name")
    job = native.open_job(job_name)
    stack.callback(native.call, "CloseHandle", job)
    own = native.k.GetCurrentProcess()
    pid, born, image = native.metadata(own)
    handoff = b / (role + "_handoff.json")
    ack = read_owner(b / (role + "_preflight.json"))
    row = read_owner(handoff, ack["handoff_sha256"])
    c.need(
        ack
        == {
            **expected,
            "seq": SLOTS[role],
            "slot": role,
            "handoff_sha256": ack["handoff_sha256"],
        }
        and (row["pid"], row["birth_filetime"], Path(row["image"]))
        == (pid, born, BASE_PYTHON)
        and row["job_name"] == job_name
        and row["job_member"] is True
        and row["owner_handle"] > 0
        and all(row[k] == v for k, v in expected.items())
        and row["slot"] == role
        and row["seq"] == SLOTS[role]
        and image == BASE_PYTHON
        and native.member(own, job),
        "Actor has no exact live registered job handoff",
    )
    return {k: incoming[k] for k in ("registration_uuid", "pid", "role", "cookie")}


def actor(path, claim, ticket, role, native):
    reader, writer = sys.stdin.buffer, sys.stdout.buffer
    # Third-party printing and raw failure information belong on the actor diagnostic stream.
    sys.stdout = sys.stderr
    handshake = reader.readline(65537)
    c.need(
        handshake.endswith(b"\n") and len(handshake) <= 65536,
        "Missing private supervisor handshake",
    )
    with ExitStack() as stack:
        binding = actor_authority(
            path, ticket, claim, role, native, stack, c.parse(handshake)
        )
        control = c.ChildControl(reader, writer, binding)
        sessions = []

        def run_science():
            custody = c.Custody()
            stack.callback(custody.close)
            install_sources(stack, custody, ticket)
            from sketch2sim.optim.hysys import WindowsProcessTable
            from tools.hysys_probes import hysys_cs4_run2a_worker as worker

            if role == "worker":

                def factory():
                    from sketch2sim.optim.hysys import HysysSession

                    c.need(
                        not sessions
                        and control.check(binding["registration_uuid"], role) is True,
                        "Repeated or revoked factory",
                    )

                    class OwnedTable(WindowsProcessTable):
                        def kill(self, pid, started):
                            return control.rpc("kill_own", pid, started) is True

                    table = OwnedTable()
                    control.rpc("census", "activation", capture_census(table))
                    session = registered_session(
                        HysysSession, table, control, binding["registration_uuid"]
                    )
                    sessions.append(session)
                    return session

                result = worker.run_registered_worker(control, factory)
            else:
                # Replay from held files on disk in a fresh process, never from the worker's in-process objects.
                b = path.parent
                package = c.parse(custody.bytes(b / "worker_package.json"))
                science = c.read_journal(custody.bytes(b / "science.jsonl"))
                lifecycle = c.read_journal(custody.bytes(b / "lifecycle.jsonl"))
                result = worker.verify_worker_record(
                    control, package, science, worker_journal=lifecycle
                )
                plan = independent_plan(
                    worker.science,
                    package,
                    result,
                    lambda: control.check(binding["registration_uuid"], role),
                )
                result = {**result, "registered_plan_sha256": plan}
                control.rpc("census", "final", capture_census(WindowsProcessTable()))
            return result

        return run_actor_work(control, sessions, run_science)


def first_error(error, observed):
    # A custom exception's __str__ or traceback formatter can block. Access the
    # built-in exception arguments directly for the first, timing-only notification.
    original = BaseException.args.__get__(error)
    summary = (
        original[0]
        if len(original) == 1 and type(original[0]) is str
        else type(error).__name__
    )
    return {"type": type(error).__name__, "summary": summary, "observed": observed}


def run_actor_work(control, sessions, operation):
    try:
        result = operation()
        control.rpc("result", result)
        return 0
    except BaseException as error:
        observed = time.monotonic()
        first = first_error(error, observed)
        secondary_errors = []
        try:
            control.rpc("child_fault", first)
        except BaseException as secondary:
            secondary_errors.append(secondary)
        try:
            details = {
                **first,
                "summary": str(error),
                "traceback": "".join(traceback.format_exception(error)),
            }
            control.rpc("child_error", details)
            if (
                sessions
                and sessions[0].app is not None
                and sessions[0].own_pid is not None
            ):
                session = sessions[0]
                granted = control.rpc(
                    "emergency_lease", session.own_pid, session.own_started
                )
                if type(granted) in (int, float) and time.monotonic() < granted:
                    session.quit()
        except BaseException as secondary:
            secondary_errors.append(secondary)
        # The registered hosts have the original clock before either stderr write.
        for item in (error, *secondary_errors):
            traceback.print_exception(item, file=sys.stderr)
        return 27


def supervise_registered(host):
    try:
        return host.run()
    except BaseException as error:
        observed = host.now()
        host.fail_at(observed)
        if host.owner is None or host.job is None:
            traceback.print_exception(error, file=sys.stderr)
            return 28
        return host.emergency(error, observed=observed)


def main(argv):
    if len(argv) not in (3, 4) or argv[0] not in ("supervise", "actor"):
        raise ValueError("Original personal Run 2a owner invocation required")
    mode, filename, claim = argv[:3]
    if (mode == "supervise") != (len(argv) == 3):
        raise ValueError("Invalid private role argument count")
    path = Path(filename)
    bootstrap(path, claim)
    native = c.Windows()
    ticket, origin = verify_ticket(path, claim, native)
    if mode == "actor":
        return actor(path, claim, ticket, argv[3], native)
    with ExitStack() as stack:
        host = Host(path, claim, ticket, origin, native, stack)
        return supervise_registered(host)


if __name__ == "__main__":
    try:
        code = main(sys.argv[1:])
    except BaseException as error:
        traceback.print_exception(error, file=sys.stderr)
        code = 28
    raise SystemExit(code)
