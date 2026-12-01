"""Run 5 host custody, release and watchdog. No service or simulator starts at import."""

from __future__ import annotations

import ast
import contextlib
import csv
import ctypes
import datetime as dt
import functools
import hashlib
import io
import json
import math
import os
import re
import shutil
import stat
import subprocess
import sys
import threading
import time
import types
import uuid
import zipfile
from enum import IntEnum
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

if "_signed_science" in globals():
    diag = globals()["_signed_science"]
else:
    from tools.hysys_probes import hysys_cs4_run5_recycle_diagnostic as diag


HERE = Path(__file__).resolve().parent
DRIVER = HERE / "hysys_cs4_run5_recycle_diagnostic.py"
HOST = Path(__file__).resolve()
SESSION = ROOT / "sketch2sim/optim/hysys/session.py"
PROCESSES = ROOT / "sketch2sim/optim/hysys/processes.py"
PROCESS_SHA = "3d829044d5bbdeabb07213671a519a6d90dc62a665a782f75ebde403a9a924e1"
R4_SCRIPT = HERE / "hysys_cs4_run4_d1.py"
R4_SOURCE = "a1dca53c36df0b9119540cefc64e3f56265a2a1039533f0613f11cb09430e8f0"
P16_SCRIPT = HERE / "hysys_cs4_srk_beds_oracle.py"
P16_LOG = HERE / "results/probe16_20261129_203638.jsonl"
LOG_ROOT = Path("C:/work/S2S_codex_work/runs")
R4_LOG = LOG_ROOT / "x2_run4_20261130T153919537"
R4_D1 = ROOT / "runs/m1_cs4/d1" / diag.R4_D1_ID
HISTORY = ROOT / "logs/codex_work/runs/x2_run4_20261130T153919537_custody"
R4_CASE = R4_D1 / "base.hsc"
RESERVATION = ROOT / "runs/m1_cs4/run5"
MARKER = Path(
    "C:/Users/haoch/AppData/Local/Claude-Data/claude_pzs8sxrjxfjjc/side-session-notes/local_32b3db0d-3163-4422-8584-e6563abb5390/HYSYS_RUN_IN_PROGRESS.md"
)
INTERPRETER = ROOT / ".venv/Scripts/python.exe"
BASE_PYTHON = Path(r"C:\Users\haoch\AppData\Local\Python\pythoncore-3.13-64\python.exe")
VENV_CONFIG = ROOT / ".venv/pyvenv.cfg"
INTERPRETER_PINS = {
    INTERPRETER: "4e67d9e9a3673aa7b6219f1280d5ec3f1b6c0d5bd98ea8688c72d0cb7582d664",
    BASE_PYTHON: "7c2fc2b303a4ee3cc14cc17b47bc6e8bca98c78792edd123b846a560da44b203",
    VENV_CONFIG: "0ee173c892eaee50a6d9110a5ac73ff89dec299a12aafbb048b1f1795a7295b9",
}
ARCHIVE_DIGEST = "2ac58b455af483311933f3236db14fb251abb35c1479bf37ef58dd47b95f42df"
ZIP_DIGEST = "e1124982c0afbead6d866fc411d4f555215cc582c68625afa26126b8570e4eb1"
ARCHIVED_INPUTS = {
    "optim_settings.xlsx": "bf988aded11b4ce7b2dbd3b0ffa9578b5375db3c936d0ba53e4988657406864f",
    "hysys_com_facts.json": "ce05539172ba262a877c8ce66db793dc36f3318f1693343c29f33abbe784b3b2",
}
PROTECTED = {
    HERE
    / "results/probe11_cs4_oracle.hsc": "e53fc107678c3ff87753acf06b2b65ff5dd0d1a6f9244fba43337fb9245b2b60",
    HERE
    / "results/probe16_cs4_oracle.hsc": "9d5ee289261abe28edbc5327f8cddb3e477fe4bc6bd982b27445c8744636d048",
    HERE / "results/probe16_cs4_oracle.json": diag.P16_NUMERIC,
}
STAGES = {
    "preflight": 155,
    "startup": 582,
    "open": 330,
    "reopened": 120,
    "hot": 330,
    "return": 330,
    "close": 120,
    "quit": 580,
    "postflight": 155,
}
KILL_ALLOWANCE = 120
CENSUS_ALLOWANCE = 120
REPORT_ALLOWANCE = 10
MAIN_LIMIT = sum(STAGES.values()) + 200
OUTER_LIMIT = MAIN_LIMIT + KILL_ALLOWANCE + CENSUS_ALLOWANCE + REPORT_ALLOWANCE
# Haochen approved exactly 3,152 seconds for Run 5 alone on 2026-11-30.
APPROVED_LIMIT = 3152


def checked(ok, message):
    diag.required(ok, message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def strict_json(data):
    def obj(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError("duplicate JSON field")
        return result

    def bad(word):
        raise ValueError("nonfinite JSON value " + word)

    return json.loads(data, object_pairs_hook=obj, parse_constant=bad)


def canonical(value):
    return (
        json.dumps(
            value,
            ensure_ascii=True,
            allow_nan=False,
            sort_keys=True,
            separators=(",", ":"),
        )
        + "\n"
    ).encode("ascii")


def write_new(path, value):
    with path.open("xb") as f:
        f.write(canonical(value))
        f.flush()
        os.fsync(f.fileno())


def signed_source(path, digest):
    raw = path.read_bytes()
    checked(sha(raw) == digest, f"Consumed source does not match pin: {path}")
    return raw


@functools.lru_cache(maxsize=1)
def native_bindings():
    """Load only the exact signed process/session modules, without running the public package exports."""
    package = "_x2_run5_material"
    pkg = types.ModuleType(package)
    pkg.__path__ = []
    sys.modules[package] = pkg
    output = {}
    for name, path, pin in (
        ("processes", PROCESSES, PROCESS_SHA),
        ("session", SESSION, diag.SESSION_SHA),
    ):
        body = signed_source(path, pin)
        mod = types.ModuleType(package + "." + name)
        mod.__file__ = str(path)
        mod.__package__ = package
        sys.modules[mod.__name__] = mod
        exec(compile(body, str(path), "exec"), mod.__dict__)
        output[name] = mod
    return types.SimpleNamespace(**output)


@functools.lru_cache(maxsize=1)
def generic_io():
    """Use only these verified file/clock definitions. Historical top-level imports are never executed."""
    raw = signed_source(R4_SCRIPT, R4_SOURCE)
    names = {
        "Exit",
        "Refusal",
        "sha256",
        "registration_path",
        "distinct_copy",
        "path_id",
        "hold_identity",
        "file_custody",
        "HeldEvidence",
        "windows_file",
        "mark_for_deletion",
        "wall_stage",
        "host_ac_power",
        "clear_census",
        "original_marker_absent",
    }
    nodes = [
        n
        for n in ast.parse(raw, filename=str(R4_SCRIPT)).body
        if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name in names
    ]
    checked({n.name for n in nodes} == names, "Frozen guard definitions unavailable")
    module = types.ModuleType("_run5_signed_file_guards")
    module.__dict__.update(
        {
            "time": time,
            "threading": threading,
            "os": os,
            "ctypes": ctypes,
            "stat": stat,
            "hashlib": hashlib,
            "Path": Path,
            "contextmanager": contextlib.contextmanager,
            "IntEnum": IntEnum,
            "LIVE_MARKER": MARKER,
        }
    )
    exec(
        compile(ast.Module(body=nodes, type_ignores=[]), str(R4_SCRIPT), "exec"),
        module.__dict__,
    )
    module.host_census = host_census
    return module


def unexpired(end, clock=time.monotonic):
    if clock() >= end:
        raise diag.DiagnosticStop(diag.Exit.WATCHDOG, "Run 5 deadline expired")


def held_file(path, hex_digest, guard, *, protected=False):
    return guard.hold(path, digest=hex_digest, protected=protected)


def historical(guard, files):
    """Use the existing signed originals/receipt archive, irrespective of later live workbook updates."""

    def data(p, digest):
        held_file(p, digest, guard)
        return p.read_bytes()

    manifest = strict_json(data(HISTORY / "archive_manifest.json", ARCHIVE_DIGEST))
    zip_bytes = data(HISTORY / "host_receipt.zip", ZIP_DIGEST)
    for name, digest in ARCHIVED_INPUTS.items():
        held_file(HISTORY / name, digest, guard)
    src = manifest["source_run"]
    outcome = manifest["result"]
    checked(
        src["run_number"] == 4
        and src["d1_run_id"] == diag.R4_D1_ID
        and src["registration_uuid"] == diag.R4_UUID
        and src["frozen_driver"]["sha256"] == R4_SOURCE
        and src["shared_session_sha256"] == diag.SESSION_SHA,
        "Archive source run differs",
    )
    audit = manifest["public_original_location_audit"]
    checked(
        audit["before_and_after_evidence_copy_equal"] is True
        and audit["result"]["verified"] is True
        and audit["result"]["child_exit"] == 11
        and audit["result"]["purpose_met"] is True
        and audit["result"]["registration_uuid"] == diag.R4_UUID
        and (
            outcome["gate_exit_code"],
            outcome["within"],
            outcome["outside"],
            outcome["missing"],
        )
        == (11, 192, 16, 0)
        and outcome["accepted_e1_base"] is False
        and outcome["host_removed_marker"] is True,
        "Historical owner audit does not establish R4 mismatch",
    )
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as archive:
        members = manifest["host_receipt_zip"]["members"]
        checked(
            len(members) == len(archive.namelist()) == 9
            and set(archive.namelist()) == {m["zip_member"] for m in members},
            "Receipt ZIP member set differs",
        )
        receipts = {}
        for m in members:
            raw = archive.read(m["zip_member"])
            sig = m["original_identity_at_preservation"]
            checked(
                sha(raw) == sig["sha256"] and len(raw) == sig["size"],
                "Archived host receipt differs",
            )
            original = Path(m["original_path"])
            guard.hold(original, fingerprint=sig)
            if original.suffix == ".json":
                receipts[original.name] = strict_json(raw)
        proof = receipts["verified_closeout.json"]
        checked(
            proof["child_exit"] == 11
            and proof["purpose_met"] is True
            and proof["registration_uuid"] == diag.R4_UUID
            and files.clear_census(proof["host_after"]),
            "Run 4 closeout is not a clean mismatch",
        )
    for row in manifest["referenced_host_and_scientific_files"]:
        p = Path(row["original_path"])
        guard.hold(p, fingerprint=row["native_evidence_record"])
    checked(
        guard.records[str(files.registration_path(R4_CASE))]["sha256"] == diag.CASE_SHA,
        "Wrong historical case",
    )
    summary = strict_json((R4_LOG / "protocol/summary.json").read_bytes())
    checked(
        summary["run_id"] == diag.R4_D1_ID
        and summary["d1_version"] == diag.R4_PROFILE
        and summary["exit_code"] == 11
        and summary["registration_uuid"] == diag.R4_UUID
        and summary["purpose_met"] is True
        and summary["base_after_close"] == {"size": 708235, "sha256": diag.CASE_SHA},
        "Wrong R4 profile or retained case",
    )
    registered = R4_LOG / "probe16_cs4_oracle.json"
    files.distinct_copy(HERE / "results/probe16_cs4_oracle.json", registered)
    probe = strict_json(data(registered, diag.P16_NUMERIC))
    p16j = [strict_json(line) for line in data(P16_LOG, diag.P16_JOURNAL).splitlines()]
    match = strict_json((R4_D1 / "match_report.json").read_bytes())
    return diag.references(probe, match, p16j)


def hold_material(guard, files, driver_sha, host_sha):
    for path, digest in [
        (DRIVER, driver_sha),
        (HOST, host_sha),
        (SESSION, diag.SESSION_SHA),
        (R4_SCRIPT, R4_SOURCE),
        (P16_SCRIPT, diag.P16_SOURCE),
        (PROCESSES, PROCESS_SHA),
    ]:
        held_file(path, digest, guard)
    for path, digest in PROTECTED.items():
        held_file(path, digest, guard, protected=True)
    for path, digest in INTERPRETER_PINS.items():
        held_file(path, digest, guard)
    return historical(guard, files)


def copy_case(original, destination, guard, files):
    files.registration_path(destination)
    with original.open("rb") as src, destination.open("xb") as dest:
        shutil.copyfileobj(src, dest)
        dest.flush()
        os.fsync(dest.fileno())
    identity = held_file(destination, diag.CASE_SHA, guard)
    historic = guard.records[str(files.registration_path(original))]
    checked(
        (identity["device"], identity["file_id"])
        != (historic["device"], historic["file_id"]),
        "Disposable case aliases the original",
    )
    return identity


def enforce_release(driver_sha, host_sha):
    diag.required(
        APPROVED_LIMIT == OUTER_LIMIT,
        "Run 5 has no approved operating limit",
        diag.Exit.CONFIGURATION,
    )
    checked(
        sha(DRIVER.read_bytes()) == driver_sha
        and sha(HOST.read_bytes()) == host_sha
        and sha(SESSION.read_bytes()) == diag.SESSION_SHA,
        "Run 5 reviewed material changed",
    )


def verify_venv_runtime():
    checked(
        Path(sys.executable) == INTERPRETER
        and Path(sys._base_executable) == BASE_PYTHON
        and Path(sys.prefix) == VENV_CONFIG.parent
        and bool(sys.flags.isolated)
        and bool(sys.flags.dont_write_bytecode)
        and sys.flags.utf8_mode == 1,
        "Expected the reviewed isolated fork virtual environment",
    )


def venv_launch_environment():
    return {**os.environ, "__PYVENV_LAUNCHER__": str(INTERPRETER)}


def run_claim_path():
    return LOG_ROOT / "x2_run5_attempt.json"


def paths_for_claim(claim, files):
    ident = claim["registration_uuid"]
    checked(str(uuid.UUID(ident, version=4)) == ident, "Invalid Run 5 registration")
    batch = files.registration_path(claim["log_dir"])
    checked(
        batch.parent == files.registration_path(LOG_ROOT)
        and re.fullmatch(r"x2_run5_[0-9]{8}T[0-9]{9}", batch.name),
        "Wrong Run 5 registered folder",
    )
    checked(
        claim["run"] == 5
        and claim["profile"] == diag.PROFILE
        and claim["r4_uuid"] == diag.R4_UUID
        and claim["source_case_sha256"] == diag.CASE_SHA
        and claim["record_sha256"] == diag.P16_NUMERIC
        and claim["session_source_sha256"] == diag.SESSION_SHA,
        "Wrong release material",
    )
    return batch


class Journal:
    def __init__(self, path, begun, registration):
        self.file = path.open("xb")
        self.begun = begun
        self.registration = registration
        self.lock = threading.Lock()

    def log(self, step, record):
        with self.lock:
            entry = {
                "run": 5,
                "registration_uuid": self.registration,
                "t_s": time.monotonic() - self.begun,
                "step": step,
                "record": diag.numeric_state(record),
            }
            self.file.write(canonical(entry))
            self.file.flush()
            os.fsync(self.file.fileno())


@contextlib.contextmanager
def hard_cutoff(end, code):
    left = end - time.monotonic()
    unexpired(end)
    timer = threading.Timer(left, lambda: os._exit(int(code)))
    timer.daemon = True
    timer.start()
    try:
        unexpired(end)
        yield
        unexpired(end)
    finally:
        timer.cancel()


def perform(session, plant, refs, copy, copy_check, log, evidence, stage):
    """Shared, injectable physical sequence. No originals pass to session.open."""
    result = diag.Exit.INCOMPLETE
    identity = None
    opened = None
    open_attempted = False
    closed = False
    try:
        with stage("startup", None):
            session.start()
            returned = (session.own_pid, session.own_started)
            diag.required(
                all(type(n) is int and n > 0 for n in returned),
                "Startup did not authenticate the Aspen process",
                diag.Exit.START_REFUSED,
            )
            identity = returned
            evidence["confirmed_owner"] = list(identity)
        with stage("open", session):
            copy_identity = copy_check()
            open_attempted = True
            evidence["case_open_attempt"] = {
                "path": str(copy),
                "identity": copy_identity,
            }
            log("case_open_attempt", evidence["case_open_attempt"])
            case = session.open(copy)
            opened = case
            evidence["case_opened"] = evidence["case_open_attempt"]
            log("case_opened", evidence["case_opened"])
        result = diag.measure(session, case, plant, refs, evidence, log, stage)
    except Exception as error:
        evidence["error"] = {"type": type(error).__name__, "message": str(error)}
        if isinstance(error, diag.DiagnosticStop):
            result = error.code
        elif type(error).__name__ == "StartRefused":
            result = diag.Exit.START_REFUSED
        elif type(error).__name__ == "SessionTimeout":
            result = diag.Exit.DEADLINE
        else:
            result = diag.Exit.PROCEDURE
    finally:
        for name, eligible, fn in (
            ("close", identity is not None and session.case is not None, session.close),
            (
                "quit",
                identity is not None
                and (session.app is not None or session.own_pid is not None),
                session.quit,
            ),
        ):
            if eligible:
                try:
                    with stage(name, session if name == "close" else None):
                        if name == "quit":
                            current = (session.own_pid, session.own_started)
                            diag.required(
                                current == identity,
                                "Shutdown ownership differs from startup",
                                diag.Exit.CLEANUP,
                            )
                            log(
                                "shutdown_request",
                                {"pid": current[0], "started": current[1]},
                            )
                        fn()
                        if name == "close":
                            closed = True
                            evidence["case_closed"] = {"path": str(copy), "save": False}
                            log("case_closed", evidence["case_closed"])
                except Exception as error:
                    evidence.setdefault("cleanup_errors", []).append(
                        {"stage": name, "error": str(error)}
                    )
                    result = diag.Exit.CLEANUP
    if identity is None or not any(
        r.get("pid") == identity[0]
        and (r.get("quit") is True or r.get("killed") is True)
        for r in evidence["session_exits"]
    ):
        evidence["verified_shutdown"] = False
    else:
        evidence["verified_shutdown"] = not evidence.get("cleanup_errors") and (
            not open_attempted or (opened is not None and closed)
        )
    if open_attempted and (opened is None or not closed):
        evidence["unverified_case_close"] = (
            "An Open or Activate may have acquired a case without a proved Close(False)."
        )
        log(
            "case_close_uncertain",
            {"path": str(copy), "reason": evidence["unverified_case_close"]},
        )
    evidence["unreached_scientific_observations"] = [
        name
        for name in ("reopened", "hot_move", "return_move", "return")
        if name not in evidence
        or (
            name.endswith("_move") and evidence[name].get("checkpoint_reached") is False
        )
    ]
    return result


class WindowsKernel:
    """Query and terminate only the kernel process object on which identity was checked."""

    def __init__(self):
        from ctypes import wintypes as wt

        self.wt = wt
        self.api = ctypes.WinDLL("kernel32", use_last_error=True)

        class Proc(ctypes.Structure):
            _fields_ = [
                ("dwSize", wt.DWORD),
                ("cntUsage", wt.DWORD),
                ("pid", wt.DWORD),
                ("heap", ctypes.c_size_t),
                ("module", wt.DWORD),
                ("threads", wt.DWORD),
                ("parent", wt.DWORD),
                ("priority", wt.LONG),
                ("flags", wt.DWORD),
                ("image", wt.WCHAR * 260),
            ]

        self.record = Proc
        declarations = {
            "CreateToolhelp32Snapshot": (wt.HANDLE, (wt.DWORD, wt.DWORD)),
            "Process32FirstW": (wt.BOOL, (wt.HANDLE, ctypes.POINTER(Proc))),
            "Process32NextW": (wt.BOOL, (wt.HANDLE, ctypes.POINTER(Proc))),
            "CloseHandle": (wt.BOOL, (wt.HANDLE,)),
            "OpenProcess": (wt.HANDLE, (wt.DWORD, wt.BOOL, wt.DWORD)),
            "GetProcessTimes": (
                wt.BOOL,
                (wt.HANDLE, *(ctypes.POINTER(wt.FILETIME),) * 4),
            ),
            "GetProcessId": (wt.DWORD, (wt.HANDLE,)),
            "QueryFullProcessImageNameW": (
                wt.BOOL,
                (wt.HANDLE, wt.DWORD, wt.LPWSTR, ctypes.POINTER(wt.DWORD)),
            ),
            "WaitForSingleObject": (wt.DWORD, (wt.HANDLE, wt.DWORD)),
            "TerminateProcess": (wt.BOOL, (wt.HANDLE, wt.UINT)),
        }
        for name, (restype, args) in declarations.items():
            member = getattr(self.api, name)
            member.restype = restype
            member.argtypes = args

    def snapshot(self):
        handle = self.api.CreateToolhelp32Snapshot(2, 0)
        if handle in (None, ctypes.c_void_p(-1).value):
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            row = self.record()
            row.dwSize = ctypes.sizeof(row)
            if not self.api.Process32FirstW(handle, ctypes.byref(row)):
                raise ctypes.WinError(ctypes.get_last_error())
            out = {}
            while True:
                if row.pid in out or not row.image:
                    raise ValueError("Ambiguous process snapshot")
                out[row.pid] = (row.image, row.threads)
                if not self.api.Process32NextW(handle, ctypes.byref(row)):
                    err = ctypes.get_last_error()
                    if err != 18:
                        raise ctypes.WinError(err)
                    break
            if os.getpid() not in out or out[os.getpid()][1] < 1:
                raise ValueError("Incomplete process snapshot")
            return out
        finally:
            self.api.CloseHandle(handle)

    @contextlib.contextmanager
    def process(self, pid, terminate=False):
        access = 0x1000 | 0x100000 | (1 if terminate else 0)
        h = self.api.OpenProcess(access, False, pid)
        if not h:
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            yield h
        finally:
            self.api.CloseHandle(h)

    def identity(self, handle):
        dates = [self.wt.FILETIME() for i in range(4)]
        if not self.api.GetProcessTimes(handle, *(ctypes.byref(x) for x in dates)):
            raise ctypes.WinError(ctypes.get_last_error())
        path = ctypes.create_unicode_buffer(32768)
        length = self.wt.DWORD(len(path))
        if not self.api.QueryFullProcessImageNameW(
            handle, 0, path, ctypes.byref(length)
        ):
            raise ctypes.WinError(ctypes.get_last_error())
        pid = int(self.api.GetProcessId(handle))
        if pid <= 0:
            raise ctypes.WinError(ctypes.get_last_error())
        return (
            pid,
            (int(dates[0].dwHighDateTime) << 32) | int(dates[0].dwLowDateTime),
            Path(path.value).name.casefold(),
        )

    def terminate(self, handle):
        # Wait only on this same object. An object already ended does not authorize a kill.
        if self.api.WaitForSingleObject(handle, 0) != 258:
            return False
        return bool(self.api.TerminateProcess(handle, 1))


def tasklist_images(raw, caller):
    """Require a valid complete unfiltered CSV including the caller; tasklist diagnostics cannot be a clear census."""
    images = {}
    for row in csv.reader(io.StringIO(raw.strip()), strict=True):
        if (
            len(row) != 5
            or not row[0]
            or not re.fullmatch(r"[0-9]+", row[1])
            or not all(v.strip() for v in row)
        ):
            raise ValueError("Malformed native process listing")
        pid = int(row[1])
        name = row[0].strip().casefold()
        if pid in images:
            raise ValueError("Duplicate native process ID")
        images[pid] = name
    if images.get(caller) != "python.exe":
        raise ValueError("Native process listing omits this interpreter")
    return images


class Run5ProcessTable:
    def __init__(self, timeout_s=20, *, kernel=None, listing=None):
        self.timeout_s = timeout_s
        self.kernel = WindowsKernel() if kernel is None else kernel
        self.listing = listing if listing is not None else self._list

    def _list(self):
        command = [
            str(Path(os.environ["SystemRoot"]) / "System32/tasklist.exe"),
            "/FO",
            "CSV",
            "/NH",
        ]
        raw = subprocess.run(
            command,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=self.timeout_s,
            check=True,
        ).stdout
        return os.fsdecode(raw) if raw.isascii() else raw.decode("oem")

    def listed(self):
        try:
            entries = tasklist_images(self.listing(), os.getpid())
            one = {pid for pid, name in entries.items() if name == "aspenhysys.exe"}
            snapshot = self.kernel.snapshot()
            two = {
                pid
                for pid, (name, count) in snapshot.items()
                if name.casefold() == "aspenhysys.exe"
            }
            if one != two:
                raise ValueError("Native process enumerations disagree")
            return frozenset(one)
        except (
            OSError,
            ValueError,
            UnicodeError,
            csv.Error,
            subprocess.SubprocessError,
        ) as e:
            raise native_bindings().processes.ProcessTableError(str(e)) from e

    def entries(self, pids):
        try:
            snapshot = self.kernel.snapshot()
        except (OSError, ValueError) as e:
            raise native_bindings().processes.ProcessTableError(str(e)) from e
        result = {}
        for pid in pids:
            if pid not in snapshot:
                continue
            name, threads = snapshot[pid]
            if name.casefold() != "aspenhysys.exe":
                continue
            if threads == 0:
                result[pid] = native_bindings().processes.Entry(0, None)
                continue
            try:
                with self.kernel.process(pid) as h:
                    native_pid, birth, image = self.kernel.identity(h)
                    if (native_pid, image) != (pid, "aspenhysys.exe") or birth <= 0:
                        continue
                    result[pid] = native_bindings().processes.Entry(threads, birth)
            except OSError:
                continue
        return result

    def kill(self, pid, started):
        try:
            with self.kernel.process(pid, terminate=True) as h:
                if self.kernel.identity(h) != (pid, started, "aspenhysys.exe"):
                    return False
                return self.kernel.terminate(h)
        except (OSError, ValueError):
            return False


def host_census(remaining):
    unexpired(time.monotonic() + remaining)
    table = Run5ProcessTable(timeout_s=min(20, remaining))
    c = native_bindings().processes.census(table)
    return {
        "running": sorted(c.running),
        "ended": sorted(c.ended),
        "unreadable": sorted(c.unreadable),
        "error": c.error,
        "may_start": c.may_start,
    }


class SingleKill:
    """The shared session and outer timers can request at most one native termination per verified PID/birth."""

    def __init__(self, table):
        self.table = table
        self.lock = threading.Lock()
        self.attempts = set()

    def listed(self):
        return self.table.listed()

    def entries(self, pids):
        return self.table.entries(pids)

    def kill(self, pid, started):
        with self.lock:
            if (pid, started) in self.attempts:
                return False
            self.attempts.add((pid, started))
        return self.table.kill(pid, started)


def exchange_ready(
    path, expected, deadline, files, guard, clock=time.monotonic, sleeper=time.sleep
):
    """The other process publishes this new file exclusively before a positive launch handoff."""
    while not path.exists():
        unexpired(deadline, clock)
        sleeper(min(0.025, max(0, deadline - clock())))
    unexpired(deadline, clock)
    wanted = sha(canonical(expected))
    # The Windows rename publishes a previously flushed and closed private file.
    guard.hold(path, digest=wanted)
    unexpired(deadline, clock)


def publish_handshake(path, record):
    # Exclusive final rename on Windows, after the private temporary file is closed.
    staging = path.with_suffix(".pending")
    write_new(staging, record)
    staging.rename(path)


def native_child(claim, token, files, guard, refs, copy_id):
    HysysSession = native_bindings().session.HysysSession

    batch = paths_for_claim(claim, files)
    checked(
        sha(token.encode("ascii")) == claim["handoff_sha256"]
        and os.getppid() == claim["supervisor_pid"],
        "Child is not the registered supervisor handoff",
    )
    checked(
        strict_json((batch / "registration.json").read_bytes()) == claim
        and strict_json(run_claim_path().read_bytes()) == claim,
        "Registration records disagree",
    )
    with files.windows_file(MARKER, 0x80000000, 7, 3, "rb") as m:
        checked(m.read() == canonical(claim), "Marker does not authenticate this child")
    write_new(batch / "child_claim.json", claim)
    begun = claim["started_monotonic"]
    copy = RESERVATION / "run4_forensic_copy.hsc"
    journal = Journal(batch / "run5.jsonl", begun, claim["registration_uuid"])
    evidence = {
        "run": 5,
        "profile": diag.PROFILE,
        "registration_uuid": claim["registration_uuid"],
        "r4_uuid": diag.R4_UUID,
        "source_case_sha256": diag.CASE_SHA,
        "session_exits": [],
        "diagnostic_only": True,
        "accepted_base": False,
    }

    def log(step, record):
        journal.log(step, record)
        if step == "exit":
            evidence["session_exits"].append(record)

    session = HysysSession(
        processes=SingleKill(Run5ProcessTable(timeout_s=20)),
        visible=False,
        log=log,
        start_timeout_s=300,
        quit_wait_s=90,
        kill_wait_s=30,
        pid_wait_s=10,
        poll_s=2,
    )
    deadline = begun + MAIN_LIMIT
    emergency_claim = threading.Lock()

    def emergency(name):
        if not emergency_claim.acquire(blocking=False):
            return
        # The shared session has positively recorded PID AND creation time only
        # after activation. A pending activation never authorizes a process kill.
        pid, started = session.own_pid, session.own_started
        action = "unverified Aspen left untouched"
        killed = False
        if type(pid) is int and type(started) is int:
            killed = session._kill(pid, started)
            action = "authenticated Aspen kill attempted"
        try:
            write_new(
                batch / "emergency.json",
                {
                    "registration_uuid": claim["registration_uuid"],
                    "stage": name,
                    "pid": pid,
                    "started": started,
                    "termination_acknowledged_or_already_gone": killed,
                    "action": action,
                    "elapsed_s": time.monotonic() - begun,
                },
            )
        finally:
            os._exit(int(diag.Exit.WATCHDOG))

    @contextlib.contextmanager
    def stage(name, com):
        start = time.monotonic()
        stop = min(start + STAGES[name], deadline)
        unexpired(stop)
        phase = {
            "registration_uuid": claim["registration_uuid"],
            "stage": name,
            "begun": start,
            "deadline": stop,
        }
        publish_handshake(batch / ("stage_" + name + ".json"), phase)
        with files.wall_stage(
            name,
            stop - time.monotonic(),
            emergency,
            stop_before_dispatch=True,
            absolute_cutoff=stop,
        ):
            disposition = "returned"
            try:
                log("enter", {"stage": name, "absolute_deadline": stop})
                if name == "startup":
                    unexpired(begun + STAGES["preflight"])
                unexpired(stop)
                yield
            except BaseException:
                disposition = "raised"
                raise
            finally:
                unexpired(stop)
                log("stage_exit", {"stage": name, "disposition": disposition})
                publish_handshake(
                    batch / ("returned_" + name + ".json"),
                    {
                        **phase,
                        "completed": time.monotonic(),
                        "disposition": disposition,
                    },
                )

    def verify_copy():
        current = files.file_custody(copy, distinct_from=(R4_CASE,))[0]
        checked(
            current == copy_id and current["sha256"] == diag.CASE_SHA,
            "Disposable case changed before Open",
        )

        return current

    try:
        with hard_cutoff(begun + STAGES["preflight"], diag.Exit.WATCHDOG):
            probe = diag.new_reference_module(P16_SCRIPT, log)
            ready = {
                "registration_uuid": claim["registration_uuid"],
                "pid": os.getpid(),
                "proof": sha(token.encode("ascii")),
            }
            publish_handshake(batch / "activation_ready.json", ready)
            exchange_ready(
                batch / "activation_go.json",
                ready,
                begun + STAGES["preflight"],
                files,
                guard,
            )
        with files.wall_stage(
            "main",
            deadline - time.monotonic(),
            emergency,
            stop_before_dispatch=True,
            absolute_cutoff=deadline,
        ):
            code = perform(
                session,
                diag.Plant(probe, log),
                refs,
                copy,
                verify_copy,
                log,
                evidence,
                stage,
            )
            evidence["postflight_started"] = time.monotonic()
            with hard_cutoff(
                min(evidence["postflight_started"] + STAGES["postflight"], deadline),
                diag.Exit.WATCHDOG,
            ):
                publish_handshake(
                    batch / "postflight_started.json",
                    {
                        "registration_uuid": claim["registration_uuid"],
                        "monotonic": evidence["postflight_started"],
                    },
                )
                evidence["exit_code"] = int(code)
                evidence["purpose_met"] = code == diag.Exit.COMPLETE
                log(
                    "diagnostic_result",
                    {"exit_code": int(code), "purpose_met": evidence["purpose_met"]},
                )
                journal.file.close()
                write_new(batch / "diagnostic.json", diag.numeric_state(evidence))
    finally:
        journal.file.close()
    return int(code)


def child_entry(token, begun, driver_sha, host_sha):
    verify_venv_runtime()
    enforce_release(driver_sha, host_sha)
    files = generic_io()
    with (
        hard_cutoff(begun + OUTER_LIMIT, diag.Exit.WATCHDOG),
        contextlib.ExitStack() as stack,
    ):
        claim = strict_json(run_claim_path().read_bytes())
        batch = paths_for_claim(claim, files)
        checked(
            claim["started_monotonic"] == begun
            and claim["script_sha256"] == driver_sha
            and claim["host_sha256"] == host_sha,
            "Wrong child material or original clock",
        )
        with hard_cutoff(begun + STAGES["preflight"], diag.Exit.WATCHDOG):
            guards = files.HeldEvidence(stack)
            refs = hold_material(guards, files, driver_sha, host_sha)
            prep = strict_json((batch / "preflight.json").read_bytes())
            checked(
                sha(canonical(prep)) == claim["preflight_sha256"],
                "Changed child preflight",
            )
            copy_id = guards.hold(
                RESERVATION / "run4_forensic_copy.hsc",
                fingerprint=prep["copy_identity"],
            )
            held_file(batch / "preflight.json", claim["preflight_sha256"], guards)
            held_file(run_claim_path(), sha(canonical(claim)), guards)
            held_file(batch / "registration.json", sha(canonical(claim)), guards)
        code = native_child(claim, token, files, guards, refs, copy_id)
        print(
            json.dumps(
                {
                    "run": 5,
                    "registration_uuid": claim["registration_uuid"],
                    "exit_code": code,
                    "log": str(batch),
                }
            ),
            flush=True,
        )
        return code


def persist_guarded(path, payload, guard):
    write_new(path, payload)
    return held_file(path, sha(canonical(payload)), guard)


def confirmed_case_close(value):
    return (
        isinstance(value, dict)
        and set(value) == {"path", "save"}
        and value["path"] == str(RESERVATION / "run4_forensic_copy.hsc")
        and value["save"] is False
    )


def checked_diagnostic(record, claim, code, refs):
    checked(
        type(code) is int
        and code in tuple(int(c) for c in diag.Exit)
        and type(record["exit_code"]) is int
        and record["exit_code"] == code
        and record["run"] == 5
        and record["purpose_met"] is (code == 0)
        and record["diagnostic_only"] is True
        and record["accepted_base"] is False
        and record["verified_shutdown"] is True
        and record["registration_uuid"] == claim["registration_uuid"]
        and record["profile"] == diag.PROFILE
        and record["r4_uuid"] == diag.R4_UUID
        and record["source_case_sha256"] == diag.CASE_SHA,
        "Result, process exit or registered evidence disagree",
    )
    owner = record["confirmed_owner"]
    checked(
        isinstance(owner, list)
        and len(owner) == 2
        and all(type(n) is int and n > 0 for n in owner)
        and any(
            row.get("pid") == owner[0]
            and (row.get("quit") is True or row.get("killed") is True)
            for row in record["session_exits"]
        ),
        "Owned shutdown lacks a matching exit receipt",
    )
    checked(
        not record.get("cleanup_errors") and "unverified_case_close" not in record,
        "Scientific summary reports uncertain cleanup",
    )
    if code == 0 or "case_opened" in record or "case_closed" in record:
        checked(
            confirmed_case_close(record.get("case_closed")),
            "Scientific summary lacks the matching private no-save close",
        )
    if code == 0:
        checked(
            record.get("baseline_problems") == []
            and record.get("returned_setting_problems") == [],
            "Unexpected conditioning",
        )
        for stage in ("reopened", "return"):
            snap = record[stage]
            rows = snap["readings"]
            checked(
                len(rows) == 208
                and rows == diag.comparison(snap["snapshot"], refs, stage)
                and all(r["observed"] is not None for r in rows)
                and snap["counts"]
                == {
                    key: diag.counts(rows, key)
                    for key in (
                        "saved",
                        "reopened" if stage == "reopened" else "first_return",
                        "r4",
                    )
                }
                and not diag.baseline_problems(snap["snapshot"], refs, snap["controls"])
                and all(
                    snap[k] == val
                    for k, val in diag.instrument(
                        snap["snapshot"], snap["controls"]["efficiency"]
                    ).items()
                ),
                "Incomplete or inconsistent 208-point scientific evidence",
            )
        checked(
            record["changes_from_reopening"]
            == diag.changes(
                record["reopened"]["readings"], record["return"]["readings"], refs
            )
            and diag.move_complete(record["hot_move"], 605.0)
            and diag.move_complete(record["return_move"], 600.0)
            and record["hot_vs_P16"] == diag.read_hot(record["hot_move"], refs.hot),
            "Matched heater sequence differs",
        )
    return record["purpose_met"]


def completed_stage_files(batch, claim, post_origin, guard):
    """Read back the actual positive stage sequence and bind its original deadlines at closeout."""
    records = {}
    prior = claim["started_monotonic"]
    main = prior + MAIN_LIMIT
    for name in ("startup", "open", "reopened", "hot", "return", "close", "quit"):
        entered = batch / ("stage_" + name + ".json")
        returned = batch / ("returned_" + name + ".json")
        for path in (entered, returned):
            records[str(path)] = guard.hold(path)
        start = strict_json(entered.read_bytes())
        done = strict_json(returned.read_bytes())
        checked(
            start["registration_uuid"] == claim["registration_uuid"]
            and start["stage"] == name
            and all(
                type(v) in (float, int) and math.isfinite(v)
                for v in (start["begun"], start["deadline"], done["completed"])
            )
            and start["deadline"] == min(main, start["begun"] + STAGES[name])
            and done.get("disposition") == "returned"
            and all(done[k] == v for k, v in start.items())
            and prior <= start["begun"] <= done["completed"] < start["deadline"]
            and done["completed"] <= post_origin,
            "Invalid or out-of-order scientific stage timing",
        )
        if name == "startup":
            checked(
                start["begun"] < claim["started_monotonic"] + STAGES["preflight"],
                "Late startup dispatch",
            )
        prior = done["completed"]
    return records


def verified_journal(lines, claim, outcome, copy_identity):
    """A survey or a child summary cannot supply missing lifecycle and scientific observations."""
    code = outcome["exit_code"]
    checked(
        bool(lines)
        and all(
            row.get("run") == 5
            and row.get("registration_uuid") == claim["registration_uuid"]
            and type(row.get("t_s")) in (float, int)
            and 0 <= row["t_s"] < OUTER_LIMIT
            for row in lines
        )
        and [r["t_s"] for r in lines] == sorted(r["t_s"] for r in lines),
        "Journal identity or elapsed time differs",
    )
    by_step = {}
    for i, line in enumerate(lines):
        by_step.setdefault(line["step"], []).append((i, line["record"]))

    def exactly(name, expected=None):
        found = by_step.get(name, [])
        checked(len(found) == 1, "Expected one journal event: " + name)
        pos, body = found[0]
        if expected is not None:
            checked(body == expected, "Scientific journal differs: " + name)
        return pos, body

    checked(
        not outcome.get("cleanup_errors")
        and "unverified_case_close" not in outcome
        and not by_step.get("case_close_uncertain"),
        "Summary or journal reports uncertain cleanup",
    )
    start_i, start = exactly("start")
    checked(
        [start.get("pid"), start.get("started")] == outcome["confirmed_owner"],
        "Journal lacks a matching session PID/birth",
    )
    timeline = [start_i]
    for event in ("case_open_attempt", "case_opened"):
        if event in outcome:
            expected = {
                "path": str(RESERVATION / "run4_forensic_copy.hsc"),
                "identity": copy_identity,
            }
            checked(outcome[event] == expected, "Case evidence references another file")
            timeline.append(exactly(event, expected)[0])
    if "case_opened" in outcome:
        op_i, op = exactly("open")
        checked(
            op["path"] == str(RESERVATION / "run4_forensic_copy.hsc")
            and timeline[-2] < op_i < timeline[-1],
            "Native Open receipt differs",
        )
    for target, name in ((None, "reopened"), (605.0, "hot"), (600.0, "return")):
        if target is not None and name + "_move" in outcome:
            observed = outcome[name + "_move"]
            phase = by_step.get(name + "_checkpoint", [])
            if phase:
                pos, rec = exactly(name + "_checkpoint")
                checked(
                    all(rec.get(k) == v for k, v in observed.items())
                    and rec["target_C"] == target,
                    "Recorded temperature checkpoint differs",
                )
                if move_proof := next(
                    (
                        o
                        for o in by_step.get("move_observed", [])
                        if o[1].get("target_C") == target
                    ),
                    None,
                ):
                    obs_i, raw = move_proof
                    checked(
                        all(observed.get(k) == v for k, v in raw.items()),
                        "Observed quantities differ from scientific summary",
                    )
                    if code == 0:
                        held = [
                            (i, r)
                            for i, r in by_step.get("heater_held_readback", [])
                            if r.get("target_C") == target
                        ]
                        checked(
                            len(held) == 1 and held[0][1].get("held_read_C") == target,
                            "Missing or wrong held reading",
                        )
                        releases = [
                            (i, r)
                            for i, r in by_step.get("release", [])
                            if held[0][0] < i < obs_i and r == observed["release"]
                        ]
                        checked(
                            len(releases) == 1,
                            "Release journal differs from measured motion",
                        )
                        timeline.extend((held[0][0], releases[0][0], obs_i))
                elif code == 0:
                    checked(False, "Native move observations missing")
                timeline.append(pos)
            else:
                partial = by_step.get("move_interrupted", [])
                checked(
                    code != 0 and any(item == observed for _, item in partial),
                    "Interrupted physical move has no journal record",
                )
        if name in ("reopened", "return") and name in outcome:
            timeline.append(exactly(name, outcome[name])[0])
    if "case_opened" in outcome or code == 0 or "case_closed" in outcome:
        closed_i, closed = exactly("case_closed")
        checked(
            confirmed_case_close(closed)
            and confirmed_case_close(outcome.get("case_closed"))
            and closed == outcome["case_closed"],
            "Scientific and journal no-save close evidence differs",
        )
        timeline.append(closed_i)
    q_i, shutdown = exactly(
        "shutdown_request", {"pid": start["pid"], "started": start["started"]}
    )
    timeline.append(q_i)
    e_i, exit_ = exactly("exit")
    checked(
        outcome["session_exits"] == [exit_] and exit_["pid"] == start["pid"],
        "Native exit does not match the observed startup",
    )
    last, _ = exactly(
        "diagnostic_result", {"exit_code": code, "purpose_met": outcome["purpose_met"]}
    )
    timeline.extend((e_i, last))
    if code == 0:
        checked(
            [r.get("target_C") for _, r in by_step.get("heater_held_readback", [])]
            == [605.0, 600.0]
            and [r.get("target_C") for _, r in by_step.get("move_observed", [])]
            == [605.0, 600.0]
            and len(by_step.get("release", [])) == 2,
            "Successful journal contains different physical moves",
        )
    if code == 0:
        checked(
            all(
                k in outcome
                for k in (
                    "case_open_attempt",
                    "case_opened",
                    "reopened",
                    "hot_move",
                    "return_move",
                    "return",
                    "case_closed",
                )
            ),
            "Successful summary is missing a phase",
        )
    checked(
        timeline == sorted(timeline)
        and len(set(timeline)) == len(timeline)
        and last == len(lines) - 1,
        "Journal order differs",
    )


def terminal_proof(batch, claim, code, refs, guard, files):
    checked(paths_for_claim(claim, files) == batch, "Wrong batch at terminal")
    locked = {}
    for name in (
        "registration.json",
        "child_claim.json",
        "activation_ready.json",
        "activation_go.json",
        "preflight.json",
        "postflight_started.json",
        "stdout.txt",
        "stderr.txt",
        "run5.jsonl",
        "diagnostic.json",
    ):
        p = batch / name
        expected = (
            sha(canonical(claim))
            if name in ("registration.json", "child_claim.json")
            else None
        )
        if name == "preflight.json":
            expected = claim["preflight_sha256"]
        locked[str(p)] = guard.hold(p, digest=expected)
    ready = strict_json((batch / "activation_ready.json").read_bytes())
    go = strict_json((batch / "activation_go.json").read_bytes())
    checked(
        ready == go
        and ready.get("registration_uuid") == claim["registration_uuid"]
        and type(ready.get("pid")) is int
        and ready["pid"] > 0
        and ready.get("proof") == claim["handoff_sha256"],
        "Terminal child handoff differs",
    )
    summary = strict_json((batch / "diagnostic.json").read_bytes())
    met = checked_diagnostic(summary, claim, code, refs)
    if met:
        locked.update(
            completed_stage_files(batch, claim, summary["postflight_started"], guard)
        )
    stdout = strict_json((batch / "stdout.txt").read_bytes().splitlines()[-1])
    checked(
        stdout
        == {
            "run": 5,
            "registration_uuid": claim["registration_uuid"],
            "exit_code": code,
            "log": str(batch),
        },
        "Child terminal stdout differs",
    )
    lines = [
        strict_json(line) for line in (batch / "run5.jsonl").read_bytes().splitlines()
    ]
    prep = strict_json((batch / "preflight.json").read_bytes())
    verified_journal(lines, claim, summary, prep["copy_identity"])
    checked(
        lines[-1]["step"] == "diagnostic_result"
        and lines[-1]["record"] == {"exit_code": code, "purpose_met": met},
        "Journal differs from actual child exit",
    )
    checked(
        type(summary["postflight_started"]) in (float, int)
        and math.isfinite(summary["postflight_started"])
        and claim["started_monotonic"]
        <= summary["postflight_started"]
        < claim["started_monotonic"] + MAIN_LIMIT,
        "Invalid postflight clock",
    )
    return {
        "child_exit": code,
        "purpose_met": met,
        "scientific_files": locked,
        "postflight_started": summary["postflight_started"],
    }


def supervisor(begun, driver_sha, host_sha):
    with hard_cutoff(begun + OUTER_LIMIT, diag.Exit.WATCHDOG):
        return supervised(begun, driver_sha, host_sha)


class RegisteredDeadline(diag.DiagnosticStop):
    def __init__(self, operation_end):
        super().__init__(
            diag.Exit.WATCHDOG,
            "Registered child exceeded its deadline or reserved cleanup interval",
        )
        self.operation_end = operation_end


def wait_registered_child(child, batch, claim, clock=time.monotonic):
    """Supervise each published stage even if its Python timer is delayed. Reserve the final 10s of cleanup for reap."""
    begun = claim["started_monotonic"]
    main = begun + MAIN_LIMIT
    periods = {}
    post_path = batch / "postflight_started.json"

    def postflight_cutoff():
        if not post_path.exists():
            return None
        origin = strict_json(post_path.read_bytes())
        checked(
            origin["registration_uuid"] == claim["registration_uuid"]
            and type(origin["monotonic"]) in (int, float)
            and begun <= origin["monotonic"] <= clock(),
            "Invalid active postflight origin",
        )
        return min(main, origin["monotonic"] + STAGES["postflight"])

    while True:
        hard = main
        for name, length in STAGES.items():
            if name in ("preflight", "postflight"):
                continue
            path = batch / ("stage_" + name + ".json")
            if name not in periods and path.exists():
                r = strict_json(path.read_bytes())
                checked(
                    r["registration_uuid"] == claim["registration_uuid"]
                    and r["stage"] == name
                    and isinstance(r["begun"], (int, float))
                    and begun <= r["begun"] <= clock()
                    and r["deadline"] == min(r["begun"] + length, main),
                    "Unexpected native stage clock",
                )
                periods[name] = r
            if name in periods:
                r = periods[name]
                returned = batch / ("returned_" + name + ".json")
                if returned.exists():
                    end = strict_json(returned.read_bytes())
                    checked(
                        all(end[k] == v for k, v in r.items())
                        and end.get("disposition") in ("returned", "raised")
                        and r["begun"] <= end["completed"] < r["deadline"],
                        "Late stage completion",
                    )
                else:
                    hard = min(hard, r["deadline"])
        cut = postflight_cutoff()
        last = (
            hard + KILL_ALLOWANCE - 10
            if cut is None
            else min(cut, hard + KILL_ALLOWANCE - 10)
        )
        left = last - clock()
        if left <= 0:
            raise RegisteredDeadline(hard if cut is None else min(hard, cut))
        try:
            code = child.wait(timeout=min(0.25, left))
            cut = postflight_cutoff()
            if (
                cut is not None and clock() >= cut
            ) or clock() >= hard + KILL_ALLOWANCE - 10:
                raise RegisteredDeadline(hard if cut is None else min(hard, cut))
            return code
        except subprocess.TimeoutExpired:
            continue


def supervised(begun, driver_sha, host_sha):
    import secrets

    verify_venv_runtime()
    enforce_release(driver_sha, host_sha)
    files = generic_io()
    batch = None
    child = None
    claim = None
    cap = begun + OUTER_LIMIT
    pre_end = begun + STAGES["preflight"]
    try:
        with hard_cutoff(cap, diag.Exit.WATCHDOG), contextlib.ExitStack() as stack:
            guard = files.HeldEvidence(stack)
            with contextlib.ExitStack() as pre:
                pre.enter_context(hard_cutoff(pre_end, diag.Exit.WATCHDOG))
                checked(
                    0 <= time.monotonic() - begun < STAGES["preflight"],
                    "Owner stopwatch is out of range",
                )
                for reserved in (MARKER, run_claim_path(), RESERVATION):
                    checked(
                        not files.registration_path(reserved).exists(),
                        "Prior marker or Run 5 reservation exists",
                    )
                refs = hold_material(guard, files, driver_sha, host_sha)
                diag.required(
                    files.host_ac_power(),
                    "Connect charger before preflight",
                    diag.Exit.START_REFUSED,
                )
                before = files.host_census(pre_end - time.monotonic())
                diag.required(
                    files.clear_census(before),
                    "Host census does not allow this start",
                    diag.Exit.START_REFUSED,
                )
                unexpired(pre_end)
                checked(
                    shutil.disk_usage(RESERVATION.parent).free > R4_CASE.stat().st_size,
                    "Insufficient project disk space for the disposable case",
                )
                checked(shutil.disk_usage(LOG_ROOT).free > 0, "No free host log space")
                # Exclusive mkdir is the first permanent attempt reservation. It remains on every failure.
                files.registration_path(RESERVATION).mkdir()
                stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%S%f")[
                    :-3
                ]
                batch = files.registration_path(LOG_ROOT / ("x2_run5_" + stamp))
                batch.mkdir()
                copy = RESERVATION / "run4_forensic_copy.hsc"
                copy_id = copy_case(R4_CASE, copy, guard, files)
                preflight = {
                    "host_before": before,
                    "power_ac": True,
                    "copy_identity": copy_id,
                    "materials": dict(guard.records),
                }
                persist_guarded(batch / "preflight.json", preflight, guard)
                token = secrets.token_hex(32)
                claim = {
                    "run": 5,
                    "profile": diag.PROFILE,
                    "registration_uuid": str(uuid.uuid4()),
                    "started_monotonic": begun,
                    "supervisor_pid": os.getpid(),
                    "handoff_sha256": sha(token.encode("ascii")),
                    "script_sha256": driver_sha,
                    "host_sha256": host_sha,
                    "session_source_sha256": diag.SESSION_SHA,
                    "r4_uuid": diag.R4_UUID,
                    "source_case_sha256": diag.CASE_SHA,
                    "record_sha256": diag.P16_NUMERIC,
                    "log_dir": str(batch),
                    "preflight_sha256": sha(canonical(preflight)),
                }
                persist_guarded(run_claim_path(), claim, guard)
                persist_guarded(batch / "registration.json", claim, guard)
                marker = stack.enter_context(
                    files.windows_file(MARKER, 0xC0010000, 1, 1, "w+b")
                )
                marker.write(canonical(claim))
                marker.flush()
                os.fsync(marker.fileno())
                marker_identity = os.fstat(marker.fileno())
                marker.seek(0)
                checked(
                    marker.read() == canonical(claim),
                    "Created marker did not match registration",
                )
                outs = contextlib.ExitStack()
                stack.callback(outs.close)
                out = outs.enter_context((batch / "stdout.txt").open("xb"))
                err = outs.enter_context((batch / "stderr.txt").open("xb"))
                streams = {
                    path: {
                        "device": os.fstat(f.fileno()).st_dev,
                        "file_id": os.fstat(f.fileno()).st_ino,
                    }
                    for path, f in (
                        (batch / "stdout.txt", out),
                        (batch / "stderr.txt", err),
                    )
                }
                unexpired(pre_end)
                child = subprocess.Popen(
                    [
                        str(INTERPRETER),
                        "-I",
                        "-B",
                        "-X",
                        "utf8",
                        str(DRIVER),
                        "--registered-child",
                        driver_sha,
                        host_sha,
                        repr(begun),
                    ],
                    executable=str(BASE_PYTHON),
                    env=venv_launch_environment(),
                    stdin=subprocess.PIPE,
                    stdout=out,
                    stderr=err,
                )
                child.stdin.write(token.encode("ascii") + b"\n")
                child.stdin.close()
                ready = {
                    "registration_uuid": claim["registration_uuid"],
                    "pid": child.pid,
                    "proof": claim["handoff_sha256"],
                }
                exchange_ready(
                    batch / "activation_ready.json", ready, pre_end, files, guard
                )
                unexpired(pre_end)
                publish_handshake(batch / "activation_go.json", ready)
                unexpired(pre_end)
            # Main deadline signals only the positively authenticated Aspen in the child. The supervisor
            # waits for this child through its private emergency window, never killing Aspen by discovery.
            code = wait_registered_child(child, batch, claim)
            outs.close()
            for path, identity in streams.items():
                guard.hold(path, fingerprint=identity)
            start_p = batch / "postflight_started.json"
            guard.hold(start_p)
            start = strict_json(start_p.read_bytes())
            checked(
                start["registration_uuid"] == claim["registration_uuid"]
                and type(start["monotonic"]) in (int, float)
                and begun <= start["monotonic"] <= time.monotonic(),
                "Invalid postflight origin",
            )
            post_end = min(
                start["monotonic"] + STAGES["postflight"], begun + MAIN_LIMIT
            )
            with hard_cutoff(post_end, diag.Exit.WATCHDOG):
                proof = terminal_proof(batch, claim, code, refs, guard, files)
                checked(
                    proof["postflight_started"] == start["monotonic"],
                    "Postflight origins differ",
                )
                for path, expected in preflight["materials"].items():
                    p = Path(path)
                    if p in PROTECTED:
                        current = {**files.path_id(p), "sha256": files.sha256(p)}
                    else:
                        current = files.file_custody(p)[0]
                    checked(
                        current == expected,
                        "A protected or registered material changed: " + path,
                    )
                after = files.host_census(post_end - time.monotonic())
                checked(
                    files.clear_census(after), "Host postflight census is not clear"
                )
                marker.seek(0)
                checked(
                    marker.read() == canonical(claim)
                    and os.path.samestat(
                        marker_identity, files.registration_path(MARKER).stat()
                    ),
                    "Marker identity changed",
                )
                verified = {
                    **claim,
                    **proof,
                    "host_after": after,
                    "verified_elapsed_s": time.monotonic() - begun,
                    "inclusive_limit_s": OUTER_LIMIT,
                }
                verified_id = persist_guarded(
                    batch / "verified_closeout.json", verified, guard
                )
                unexpired(post_end)
                files.mark_for_deletion(marker)
                marker.close()
                checked(
                    files.original_marker_absent()
                    and not files.registration_path(MARKER).exists(),
                    "Marker removal could not be observed",
                )
                closing = {
                    **claim,
                    "child_exit": code,
                    "child_purpose_met": proof["purpose_met"],
                    "original_marker_removed": True,
                    "verified_receipt": verified_id,
                    "elapsed_at_absence_s": time.monotonic() - begun,
                    "inclusive_limit_s": OUTER_LIMIT,
                    "requires_matching_host_exit_and_owner_receipt": True,
                }
                close_id = persist_guarded(batch / "closeout.json", closing, guard)
                finish = {
                    **claim,
                    "supervisor_exit": code,
                    "requires_matching_owner_exit": True,
                    "closeout": close_id,
                    "elapsed_after_verified_publication_s": time.monotonic() - begun,
                    "inclusive_limit_s": OUTER_LIMIT,
                }
                persist_guarded(batch / "host_finish.json", finish, guard)
                print(
                    json.dumps(
                        {
                            "supervisor_exit": code,
                            "registration_uuid": claim["registration_uuid"],
                            "log": str(batch),
                        }
                    ),
                    flush=True,
                )
        return code
    except (Exception, KeyboardInterrupt) as error:
        failure_start = time.monotonic()
        failure_cap = min(
            cap,
            getattr(error, "operation_end", failure_start)
            + KILL_ALLOWANCE
            + CENSUS_ALLOWANCE
            + REPORT_ALLOWANCE,
        )
        python_ended = child is None
        if child is not None:
            try:
                if child.poll() is None:
                    child.kill()  # Only the exact process handle returned by this supervisor.
                child.wait(
                    timeout=min(
                        10,
                        max(
                            0,
                            failure_cap
                            - CENSUS_ALLOWANCE
                            - REPORT_ALLOWANCE
                            - time.monotonic(),
                        ),
                    )
                )
                python_ended = True
            except (OSError, subprocess.TimeoutExpired):
                python_ended = False
        after = None
        if batch is not None:
            try:
                unexpired(failure_cap - REPORT_ALLOWANCE)
                with hard_cutoff(
                    min(
                        time.monotonic() + CENSUS_ALLOWANCE,
                        failure_cap - REPORT_ALLOWANCE,
                    ),
                    diag.Exit.WATCHDOG,
                ):
                    after = files.host_census(
                        min(
                            CENSUS_ALLOWANCE,
                            failure_cap - REPORT_ALLOWANCE - time.monotonic(),
                        )
                    )
            except Exception as census_error:
                after = {"error": str(census_error), "may_start": False}
        with hard_cutoff(
            min(failure_cap, time.monotonic() + REPORT_ALLOWANCE), diag.Exit.WATCHDOG
        ):
            if batch is not None:
                try:
                    write_new(
                        batch / "closeout_uncertain.json",
                        {
                            "registration": claim,
                            "error": str(error),
                            "host_after": after,
                            "owned_python_exit_observed": python_ended,
                            "host_action": "Check the recorded exit, original marker and any remaining Aspen process.",
                        },
                    )
                except OSError:
                    pass
            print(
                "Run 5 needs host inspection: " + str(error),
                file=sys.stderr,
                flush=True,
            )
        return int(
            error.code if isinstance(error, diag.DiagnosticStop) else diag.Exit.CLEANUP
        )


# Run 4 archive-facing clock algorithms. Run 5 has its own identity, release and operating cap.
def within_budget(value):
    return (
        type(value) in (int, float)
        and 0 <= value < OUTER_LIMIT
        and math.isfinite(value)
    )


def publication_time(audit, issued_us, birth_ticks):
    """Map the NTFS birth time to each observed clock anchor, in whole-budget seconds."""
    if (
        type(issued_us) is not int
        or not 0 <= issued_us < (OUTER_LIMIT * 1_000_000)
        or type(birth_ticks) is not int
    ):
        raise ValueError("invalid publication time")
    anchors = [
        (0.0, audit["outer_origin_utc_ticks"]),
        (audit["elapsed_at_supervisor_exit_s"], audit["supervisor_exit_utc_ticks"]),
        (audit["audit_sample_elapsed_s"], audit["audit_sample_utc_ticks"]),
    ]
    if any(
        not within_budget(t) or type(utc) is not int or utc <= 0 for t, utc in anchors
    ):
        raise ValueError("invalid clock anchors")
    if not (
        anchors[0][1] <= anchors[1][1] <= anchors[2][1]
        # NTFS can timestamp a new file slightly before the prior Windows UTC
        # sample. Both clocks already have a strict one-second uncertainty.
        # Direct post-publication QPC still has to establish the actual cap.
        and anchors[2][1] - birth_ticks < 10_000_000
        and anchors[1][0] <= anchors[2][0] <= issued_us / 1_000_000
    ):
        raise ValueError("UTC and stopwatch event order cannot be established")
    # The approved boundary is in whole seconds. Decline a one-second disagreement
    # between clocks or any mapping whose one-second uncertainty touches the limit.
    estimates = [elapsed + (birth_ticks - utc) / 10_000_000 for elapsed, utc in anchors]
    if (
        max(estimates) - min(estimates) >= 1
        or min(estimates) + 1 < issued_us / 1_000_000
        or max(estimates) + 1 >= OUTER_LIMIT
    ):
        raise ValueError(
            "clock mapping fails to establish publication inside the approved duration"
        )
    return {"elapsed_at_commit_from_utc_anchors_s": estimates, "issued_us": issued_us}


def checked_publication_observation(
    batch, claim, token, issued_us, owner_digest, birth_ticks
):
    """Verify the owner's post-publication stopwatch observation, independently of UTC."""
    files = generic_io()
    proof_path = files.registration_path(batch / "publication_observation.json")
    _, body = files.file_custody(proof_path, payload=True)

    def unique_fields(pairs):
        fields = dict(pairs)
        if len(fields) != len(pairs):
            raise ValueError("duplicate post-publication observation field")
        return fields

    proof = json.loads(body, object_pairs_hook=unique_fields)
    info = token.stat()
    identity = f"{info.st_dev:016x}:{info.st_ino:032x}"
    if (
        not isinstance(proof, dict)
        or type(proof.get("run")) is not int
        or proof["run"] != 5
        or any(
            proof.get(key) != claim[key]
            for key in (
                "registration_uuid",
                "script_sha256",
                "host_sha256",
                "session_source_sha256",
            )
        )
        or proof.get("owner_exit_sha256") != owner_digest
        or proof.get("commit_name") != token.name
        or proof.get("commit_identity") != identity
        or type(proof.get("commit_birth_utc_ticks")) is not int
        or proof["commit_birth_utc_ticks"] != birth_ticks
        or proof.get("observed_in_budget") is not True
        or type(proof.get("inclusive_limit_s")) is not int
        or proof["inclusive_limit_s"] != OUTER_LIMIT
    ):
        raise ValueError(
            "post-publication observation does not bind the registered commit within budget"
        )
    start, seen, frequency = (
        proof.get(key)
        for key in ("origin_qpc_ticks", "observed_qpc_ticks", "qpc_frequency")
    )
    if (
        any(type(n) is not int or not 0 <= n < 2**63 for n in (start, seen, frequency))
        or frequency <= 0
        or start / frequency != claim["started_monotonic"]
    ):
        raise ValueError("invalid post-publication stopwatch origin or frequency")
    ticks = seen - start
    elapsed = ticks / frequency
    if (
        not 0 <= ticks < OUTER_LIMIT * frequency
        or ticks * 1_000_000 < issued_us * frequency
        or not within_budget(proof.get("observed_elapsed_s"))
        or not math.isclose(
            proof["observed_elapsed_s"], elapsed, rel_tol=0, abs_tol=math.ulp(elapsed)
        )
    ):
        raise ValueError("the exact commit lacks a pre-deadline monotonic observation")
    return elapsed


def read_owner_publication(batch, claim):
    """Read the immutable owner receipt and its unique, time-qualified NTFS publication."""
    files = generic_io()
    path = files.registration_path(batch / "owner_exit.json")
    _, raw = files.file_custody(path, payload=True)
    audit = strict_json(raw)
    digest = hashlib.sha256(raw).hexdigest()
    if (
        type(audit.get("run")) is not int
        or audit["run"] != 5
        or any(
            audit.get(k) != claim[k]
            for k in (
                "registration_uuid",
                "script_sha256",
                "host_sha256",
                "session_source_sha256",
            )
        )
        or type(audit.get("outer_origin_monotonic")) not in (int, float)
        or audit.get("outer_origin_monotonic") != claim["started_monotonic"]
        or audit.get("matched_internal_receipts") is not True
        or audit.get("clock_mapping_consistent") is not True
        or type(audit.get("observed_supervisor_exit")) is not int
        or audit["observed_supervisor_exit"] not in {int(c) for c in diag.Exit}
        or type(audit.get("inclusive_limit_s")) not in (int, float)
        or audit["inclusive_limit_s"] != OUTER_LIMIT
    ):
        raise ValueError("owner did not attest one authentic typed Run 5 exit")
    names = list(batch.glob("owner_commit_*"))
    if len(names) != 1:
        raise ValueError("one exclusive owner publication is required")
    token = files.registration_path(names[0])
    match = re.fullmatch(
        r"owner_commit_(0|[1-9][0-9]*)_([0-9a-f]{64})\.receipt", token.name
    )
    info = token.stat()
    birth_ns = getattr(info, "st_birthtime_ns", None)
    if (
        match is None
        or match.group(2) != digest
        or not stat.S_ISREG(info.st_mode)
        or info.st_size != 0
        or info.st_nlink != 1
        or type(birth_ns) is not int
    ):
        raise ValueError("published name, digest, creation time or record is invalid")
    # .NET UTC ticks count 100-ns intervals from 0001; Python birth ns start at 1970.
    birth_ticks = 621355968000000000 + birth_ns // 100
    issued_us = int(match.group(1))
    attested = publication_time(audit, issued_us, birth_ticks)
    attested["elapsed_at_monotonic_publication_observation_s"] = (
        checked_publication_observation(
            batch, claim, token, issued_us, digest, birth_ticks
        )
    )
    return audit, attested


OWNER_POWERSHELL = r"""
param([double]$origin, [datetime]$originUtc, [string]$driverHash, [string]$hostHash, [string]$sessionHash, [string]$contractHash, [long]$originTicks)
$ErrorActionPreference = 'Stop'
$now = { [Diagnostics.Stopwatch]::GetTimestamp() / [double][Diagnostics.Stopwatch]::Frequency }
$ticks = { [Diagnostics.Stopwatch]::GetTimestamp() }
$frequency = [long][Diagnostics.Stopwatch]::Frequency
if ($frequency -le 0 -or $originTicks / [double]$frequency -ne $origin) { throw 'The owner stopwatch origin differs.' }
# Fixed read-only file identity query. Compile it before any registered run or preflight.
Add-Type -TypeDefinition @"
using System;
using System.ComponentModel;
using System.Runtime.InteropServices;
using Microsoft.Win32.SafeHandles;
public static class Run5CommitFileIdentity {
    [StructLayout(LayoutKind.Sequential)]
    private struct Id { public ulong Volume; public ulong Low; public ulong High; }
    [DllImport("kernel32.dll", SetLastError=true)]
    private static extern bool GetFileInformationByHandleEx(SafeFileHandle handle, int kind, out Id value, uint size);
    public static string Read(SafeFileHandle handle) {
        Id value;
        if (!GetFileInformationByHandleEx(handle, 18, out value, 24))
            throw new Win32Exception(Marshal.GetLastWin32Error());
        return value.Volume.ToString("x16") + ":" + value.High.ToString("x16") + value.Low.ToString("x16");
    }
}
"@
$end = $origin + 3152
$root = 'C:\work\S2S_codex_work\runs'
$reservation = 'C:\work\Sketch2Simulation_FYR_fork\runs\m1_cs4\run5'
$markerPath = 'C:\Users\haoch\AppData\Local\Claude-Data\claude_pzs8sxrjxfjjc\side-session-notes\local_32b3db0d-3163-4422-8584-e6563abb5390\HYSYS_RUN_IN_PROGRESS.md'
$attempt = Join-Path $root 'x2_run5_attempt.json'

$startText = $origin.ToString('R', [Globalization.CultureInfo]::InvariantCulture)
$python = 'C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe'
$driver = 'C:\work\Sketch2Simulation_FYR_fork\tools\hysys_probes\hysys_cs4_run5_recycle_diagnostic.py'
$hostSource = 'C:\work\Sketch2Simulation_FYR_fork\tools\hysys_probes\hysys_owner_diagnostic_host.py'
$session = 'C:\work\Sketch2Simulation_FYR_fork\sketch2sim\optim\hysys\session.py'
$basePython = 'C:\Users\haoch\AppData\Local\Python\pythoncore-3.13-64\python.exe'
$venvConfig = 'C:\work\Sketch2Simulation_FYR_fork\.venv\pyvenv.cfg'
$runtime = [ordered]@{}
$runtime[$python]='4e67d9e9a3673aa7b6219f1280d5ec3f1b6c0d5bd98ea8688c72d0cb7582d664'
$runtime[$basePython]='7c2fc2b303a4ee3cc14cc17b47bc6e8bca98c78792edd123b846a560da44b203'
$runtime[$venvConfig]='0ee173c892eaee50a6d9110a5ac73ff89dec299a12aafbb048b1f1795a7295b9'

$runArgs = @('-I', '-B', '-X', 'utf8', $driver, '--host-launch', $driverHash, $hostHash, '--owner-start')
$contract = (@($python) + $runArgs + @('<monotonic origin>', $hostSource, $hostHash, $session, $sessionHash, $python, $runtime[$python], $basePython, $runtime[$basePython], $venvConfig, $runtime[$venvConfig], "__PYVENV_LAUNCHER__=$python")) -join [char]10
$sha = [Security.Cryptography.SHA256]::Create()
$bytes = [Text.UTF8Encoding]::new($false)
$hex = { param($data) [BitConverter]::ToString($data).Replace('-', '').ToLowerInvariant() }
$driverFile = $hostFile = $sessionFile = $proc = $null
$runtimeFiles = [Collections.Generic.List[IDisposable]]::new()
try {
    if ((& $hex $sha.ComputeHash($bytes.GetBytes($contract))) -ne $contractHash) { throw 'Run 5 command material differs.' }
    Import-Module (Join-Path $PSHOME 'Modules/Microsoft.PowerShell.Utility/Microsoft.PowerShell.Utility.psd1') -ErrorAction Stop
    $driverFile = [IO.File]::OpenRead($driver)
    $hostFile = [IO.File]::OpenRead($hostSource)
    if ((Get-FileHash -InputStream $hostFile -Algorithm SHA256).Hash -ne $hostHash) { throw 'Run 5 host source differs.' }
    $sessionFile = [IO.File]::OpenRead($session)
    if ((Get-FileHash -InputStream $driverFile -Algorithm SHA256).Hash -ne $driverHash) { throw 'Run 5 driver differs.' }
    if ((Get-FileHash -InputStream $sessionFile -Algorithm SHA256).Hash -ne $sessionHash) { throw 'Run 5 session ownership source differs.' }
    $info = [Diagnostics.ProcessStartInfo]::new()
    foreach ($item in $runtime.GetEnumerator()) {
        $runtimeFile = [IO.File]::OpenRead([string]$item.Key)
        $runtimeFiles.Add($runtimeFile)
        if ((Get-FileHash -InputStream $runtimeFile -Algorithm SHA256).Hash -ne $item.Value) { throw 'Run 5 runtime differs.' }
    }
    $info.FileName = $basePython
    $info.EnvironmentVariables['__PYVENV_LAUNCHER__'] = $python
    $info.Arguments = (($runArgs + $startText | ForEach-Object { '"' + $_ + '"' }) -join ' ')
    $info.UseShellExecute = $false
    $info.CreateNoWindow = $true
    if ((& $now) -ge ($origin + 155)) { throw 'Host preflight expired before creating the supervisor.' }
    $proc = [Diagnostics.Process]::Start($info)
    $left = [int][Math]::Max(0, [Math]::Floor(1000 * ($end - (& $now))))
    if (-not $proc.WaitForExit($left) -or (& $now) -ge $end) {
        if (-not $proc.HasExited) { $proc.Kill() }
        throw 'Run 5 reached its deadline. Keep the registration and check the host.'
    }
    $code = [int]$proc.ExitCode
    $observed = & $now
    $exitUtc = [DateTime]::UtcNow
    if (-not [IO.File]::Exists($attempt)) {
        if ([IO.Directory]::Exists($reservation)) {
            throw "UNCERTAIN: Run 5 was reserved at $reservation before registration. Preserve $reservation, $root, and $markerPath. Do not repeat this paste. Report exit $code and this output."
        }
        "UNCERTAIN: No readable permanent registration. Host exit $code. Preserve and check $reservation, $root and $markerPath. Do not repeat the paste. Report this output."
        return
    }
    function Is-JsonInteger($n) { return ($n -is [int] -or $n -is [long]) }
    function Is-FiniteNumber($n) {
        return (((Is-JsonInteger $n) -or $n -is [double] -or $n -is [decimal]) -and
                -not [double]::IsNaN([double]$n) -and -not [double]::IsInfinity([double]$n))
    }
    function Has-Elapsed($n) { return ((Is-FiniteNumber $n) -and $n -ge 0 -and $n -lt 3152) }
    function Has-Budget($n) { return ((Is-FiniteNumber $n) -and $n -eq 3152) }
    function Has-Identity($r) {
        return ($null -ne $r -and (Is-JsonInteger $r.run) -and $r.run -eq 5 -and
                $r.registration_uuid -is [string] -and $r.log_dir -is [string] -and $r.script_sha256 -is [string] -and
                $r.session_source_sha256 -is [string] -and $r.record_sha256 -is [string] -and
                $r.registration_uuid -ceq $claim.registration_uuid -and $r.log_dir -ceq $claim.log_dir -and (Is-JsonInteger $r.supervisor_pid) -and $r.supervisor_pid -eq $proc.Id -and
                $r.script_sha256 -ceq $driverHash -and $r.host_sha256 -ceq $hostHash -and $r.session_source_sha256 -ceq $sessionHash -and
                $r.record_sha256 -ceq '7e2160c545fc4639c91d114e0982b6bf3a0890fda8aaf3a499f9a6cc6dc4027e' -and
                (Is-FiniteNumber $r.started_monotonic) -and $r.started_monotonic -eq $origin)
    }
    $locks = [Collections.Generic.List[IDisposable]]::new()
    function Read-Audit($file) {
        $result = @{hash=$null; value=$null}
        if ([IO.File]::Exists($file) -and (([IO.File]::GetAttributes($file) -band [IO.FileAttributes]::ReparsePoint) -eq 0)) {
            $stream = [IO.File]::OpenRead($file)
            $locks.Add($stream)
            $result.hash = & $hex $sha.ComputeHash($stream)
            $stream.Position = 0
            try { $result.value = [IO.StreamReader]::new($stream).ReadToEnd() | ConvertFrom-Json } catch { }
        }
        return $result
    }
    $claim = (Read-Audit $attempt).value
    if (-not $claim -or $claim.registration_uuid -cnotmatch '^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$' -or
        -not (Has-Identity $claim)) { throw 'No matching registration for this paste.' }
    $batch = [IO.Path]::GetFullPath([string]$claim.log_dir)
    $leaf = [IO.Path]::GetFileName($batch)
    if ($leaf -cnotmatch '^x2_run5_[0-9]{8}T[0-9]{9}$' -or $batch -ne (Join-Path $root $leaf)) { throw 'Wrong Run 5 audit folder.' }
    for ($dir = [IO.DirectoryInfo]::new($batch); $null -ne $dir; $dir = $dir.Parent) {
        if (($dir.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw 'Redirected audit folder.' }
    }
    $registered = Read-Audit (Join-Path $batch 'registration.json')
    $checked = Read-Audit (Join-Path $batch 'verified_closeout.json')
    $closed = Read-Audit (Join-Path $batch 'closeout.json')
    $finish = Read-Audit (Join-Path $batch 'host_finish.json')
    $f = $finish.value
    $c = $closed.value
    $v = $checked.value
    $met = $code -eq 0
    $timed = ((& $now) - $origin)
    $matches = ((Has-Identity $registered.value) -and (Has-Identity $f) -and (Has-Identity $c) -and (Has-Identity $v) -and
        (Is-JsonInteger $f.supervisor_exit) -and $code -in @(0,1,2,3,4,5,7,8,9,10) -and $code -eq $f.supervisor_exit -and
        (Is-JsonInteger $c.child_exit) -and $code -eq $c.child_exit -and (Is-JsonInteger $v.child_exit) -and $code -eq $v.child_exit -and
        $f.requires_matching_owner_exit -is [bool] -and $f.requires_matching_owner_exit -and
        $c.requires_matching_host_exit_and_owner_receipt -is [bool] -and $c.requires_matching_host_exit_and_owner_receipt -and
        $c.original_marker_removed -is [bool] -and $c.original_marker_removed -and
        $v.purpose_met -is [bool] -and $v.purpose_met -eq $met -and $c.child_purpose_met -is [bool] -and $c.child_purpose_met -eq $met -and
        $f.closeout.sha256 -is [string] -and $closed.hash -ceq $f.closeout.sha256 -and
        $c.verified_receipt.sha256 -is [string] -and $checked.hash -ceq $c.verified_receipt.sha256 -and
        (Has-Budget $f.inclusive_limit_s) -and (Has-Budget $c.inclusive_limit_s) -and (Has-Budget $v.inclusive_limit_s) -and
        (Has-Elapsed $v.verified_elapsed_s) -and (Has-Elapsed $c.elapsed_at_absence_s) -and (Has-Elapsed $f.elapsed_after_verified_publication_s) -and
        $v.verified_elapsed_s -le $c.elapsed_at_absence_s -and $c.elapsed_at_absence_s -le $f.elapsed_after_verified_publication_s -and
        $f.elapsed_after_verified_publication_s -le ($observed-$origin))
    $sample = & $now
    $sampleUtc = [DateTime]::UtcNow
    $exitElapsed = $observed - $origin
    $sampleElapsed = $sample - $origin
    $clockTrust = ((Has-Elapsed $exitElapsed) -and (Has-Elapsed $sampleElapsed) -and $sampleElapsed -ge $exitElapsed -and
        [Math]::Abs(($exitUtc-$originUtc).TotalSeconds - $exitElapsed) -lt 1 -and
        [Math]::Abs(($sampleUtc-$originUtc).TotalSeconds - $sampleElapsed) -lt 1 -and $sampleUtc -ge $exitUtc)
    $receipt = [ordered]@{run=5; registration_uuid=$claim.registration_uuid; script_sha256=$driverHash; host_sha256=$hostHash;
        session_source_sha256=$sessionHash; outer_origin_monotonic=$origin; observed_supervisor_exit=$code; elapsed_at_supervisor_exit_s=$exitElapsed;
        audit_sample_elapsed_s=$sampleElapsed; inclusive_limit_s=3152; outer_origin_utc_ticks=$originUtc.Ticks;
        supervisor_exit_utc_ticks=$exitUtc.Ticks; audit_sample_utc_ticks=$sampleUtc.Ticks; host_finish_sha256=$finish.hash;
        matched_internal_receipts=$matches; clock_mapping_consistent=$clockTrust}
    $payload = $bytes.GetBytes(($receipt | ConvertTo-Json -Compress) + [char]10)
    $auditPath = Join-Path $batch 'owner_exit.json'
    $audit = [IO.FileStream]::new($auditPath, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write, [IO.FileShare]::None, 4096, [IO.FileOptions]::WriteThrough)
    try { $audit.Write($payload,0,$payload.Length); $audit.Flush($true) } finally { $audit.Dispose() }
    $auditHash = & $hex $sha.ComputeHash($payload)
    $reread = Read-Audit $auditPath
    if ($reread.hash -cne $auditHash -or ((& $now) -ge $end)) { throw 'External audit content or timing is uncertain.' }
    "Run 5 supervisor exit $code. Registered log $batch."
    if (-not $matches -or -not $clockTrust -or [IO.File]::Exists((Join-Path $batch 'closeout_uncertain.json'))) {
        throw "UNCERTAIN: Run 5 supervisor exit $code lacks matching complete receipts/clock. Preserve $batch, $attempt and $markerPath. Do not repeat the paste. Report this output."
    }
    if ([IO.Directory]::GetFileSystemEntries($batch, 'owner_commit_*').Length -ne 0) { throw 'A prior external publication exists.' }
    $micros = [long][Math]::Ceiling(1000000 * ((& $now) - $origin))
    if ($micros -lt 0 -or $micros -ge 3152000000) { throw 'No time remains for final audit publication.' }
    # All receipt bytes are durable and verified. Creation of this unique
    # empty name publishes their SHA. Its real NTFS birth time is checked
    # independently; a missing or late name is never accepted.
    $commit = Join-Path $batch ("owner_commit_{0}_{1}.receipt" -f $micros,$auditHash)
    $token = [IO.File]::Open($commit, [IO.FileMode]::CreateNew, [IO.FileAccess]::ReadWrite, [IO.FileShare]::None)
    try { $createdId = [Run5CommitFileIdentity]::Read($token.SafeFileHandle) } finally { $token.Dispose() }
    # Observe the actual, closed commit in this same stopwatch domain. Keep its
    # reopened object locked alongside the registration and owner JSON used above.
    $seen = [IO.File]::OpenRead($commit)
    $locks.Add($seen)
    $seenId = [Run5CommitFileIdentity]::Read($seen.SafeFileHandle)
    $names = [IO.Directory]::GetFileSystemEntries($batch, 'owner_commit_*')
    $birthTicks = [IO.File]::GetCreationTimeUtc($commit).Ticks
    if ($seen.Length -ne 0 -or $seenId -cne $createdId -or $names.Length -ne 1 -or $names[0] -cne $commit -or
        ([IO.File]::GetAttributes($commit) -band [IO.FileAttributes]::ReparsePoint) -ne 0 -or
        $reread.hash -cne $auditHash -or $reread.value.registration_uuid -cne $claim.registration_uuid -or
        $registered.value.registration_uuid -cne $claim.registration_uuid) { throw 'Could not observe the exact registered publication.' }
    $seenTicks = [long](& $ticks)
    $difference = $seenTicks - $originTicks
    $inTime = ($difference -ge 0 -and $difference -lt 3152L * $frequency -and
               $difference * 1000000L -ge $micros * $frequency)
    # Only retrospective local recording follows this observation. Its write or
    # later independent reading can finish after the recorded run endpoint.
    $observation = [ordered]@{run=5; registration_uuid=$claim.registration_uuid; script_sha256=$driverHash; host_sha256=$hostHash;
        session_source_sha256=$sessionHash; owner_exit_sha256=$auditHash; commit_name=[IO.Path]::GetFileName($commit);
        commit_identity=$seenId; commit_birth_utc_ticks=$birthTicks; origin_qpc_ticks=$originTicks;
        observed_qpc_ticks=$seenTicks; qpc_frequency=$frequency; inclusive_limit_s=3152;
        observed_elapsed_s=($difference / [double]$frequency); observed_in_budget=$inTime}
    $record = $bytes.GetBytes(($observation | ConvertTo-Json -Compress) + [char]10)
    $saved = [IO.FileStream]::new((Join-Path $batch 'publication_observation.json'), [IO.FileMode]::CreateNew,
        [IO.FileAccess]::Write, [IO.FileShare]::None, 4096, [IO.FileOptions]::WriteThrough)
    try { $saved.Write($record,0,$record.Length); $saved.Flush($true) } finally { $saved.Dispose() }
    if (-not $inTime) { throw 'The exact publication was not observed before the approved deadline.' }
    "Run 5 recorded exit $code and the in-budget closed publication. The orchestrator can audit $batch."
} catch {
    Write-Output ("UNCERTAIN: Run 5 has no verified release outcome. Preserve $root, $reservation, $attempt and $markerPath. Do not repeat the paste. Report this output. " + $_.Exception.Message)
    throw
} finally {
    if ($locks) { foreach ($held in $locks) { $held.Dispose() } }
    foreach ($runtimeFile in $runtimeFiles) { $runtimeFile.Dispose() }
    if ($proc) { $proc.Dispose() }
    if ($hostFile) { $hostFile.Dispose() }
    if ($sessionFile) { $sessionFile.Dispose() }
    if ($driverFile) { $driverFile.Dispose() }
    $sha.Dispose()
}
"""  # END RUN 5 OWNER ROUTINE


def owner_material(driver_sha, host_sha):
    """Return release text for independent review. The signed owner body is never executed here."""
    checked(
        all(re.fullmatch("[0-9a-f]{64}", x) for x in (driver_sha, host_sha)),
        "Invalid pinned digest",
    )
    material = [
        str(INTERPRETER),
        "-I",
        "-B",
        "-X",
        "utf8",
        str(DRIVER),
        "--host-launch",
        driver_sha,
        host_sha,
        "--owner-start",
        "<monotonic origin>",
        str(HOST),
        host_sha,
        str(SESSION),
        diag.SESSION_SHA,
    ]
    for path, pin in INTERPRETER_PINS.items():
        material.extend((str(path), pin))
    material.append("__PYVENV_LAUNCHER__=" + str(INTERPRETER))
    contract = sha("\n".join(material).encode("utf-8"))
    body = OWNER_POWERSHELL.removeprefix("\n")
    body_digest = sha(body.encode("utf-8"))
    paste = (
        OWNER_PASTE.replace("@HOST@", str(HOST))
        .replace("@DRIVER_SHA@", driver_sha)
        .replace("@HOST_SHA@", host_sha)
    )
    paste = (
        paste.replace("@SESSION_SHA@", diag.SESSION_SHA)
        .replace("@BODY_SHA@", body_digest)
        .replace("@CONTRACT@", contract)
    )
    return {
        "driver": driver_sha,
        "host": host_sha,
        "session": diag.SESSION_SHA,
        "body": body_digest,
        "arguments": contract,
        "paste_sha256": sha(paste.encode("utf-8")),
        "paste": paste,
    }


OWNER_PASTE = r'''& {
    $originTicks = [Diagnostics.Stopwatch]::GetTimestamp()
    $origin = $originTicks / [double][Diagnostics.Stopwatch]::Frequency
    $utc = [DateTime]::UtcNow
    $ErrorActionPreference = 'Stop'
    $hostSource = '@HOST@'
    $driverHash = '@DRIVER_SHA@'
    $hostHash = '@HOST_SHA@'
    $sessionHash = '@SESSION_SHA@'
    $f = [IO.File]::OpenRead($hostSource)
    $sha = [Security.Cryptography.SHA256]::Create()
    try {
        if ([BitConverter]::ToString($sha.ComputeHash($f)).Replace('-', '') -ne $hostHash) { throw 'Run 5 host source differs.' }
        $f.Position = 0
        $text = [IO.StreamReader]::new($f).ReadToEnd()
        $m = [regex]::Matches($text, '(?ms)^OWNER_POWERSHELL = r"""\r?\n(.*?)^"""  # END RUN 5 OWNER ROUTINE\r?$')
        if ($m.Count -ne 1) { throw 'Expected exactly one signed Run 5 owner routine.' }
        $body = $m[0].Groups[1].Value.Replace([string][char]13, '')
        $observed = [BitConverter]::ToString($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes($body))).Replace('-', '')
        if ($observed -ne '@BODY_SHA@') { throw 'Run 5 owner routine differs.' }
        & ([ScriptBlock]::Create($body)) $origin $utc $driverHash $hostHash $sessionHash '@CONTRACT@' $originTicks
    } finally { $f.Dispose(); $sha.Dispose() }
}
'''


def audit():
    """Reconstruct registered scientific output and both independent publication clocks, read only."""
    files = generic_io()
    with contextlib.ExitStack() as stack:
        guard = files.HeldEvidence(stack)
        guard.hold(run_claim_path())
        claim = strict_json(run_claim_path().read_bytes())
        batch = paths_for_claim(claim, files)
        enforce_release(claim["script_sha256"], claim["host_sha256"])
        refs = hold_material(guard, files, claim["script_sha256"], claim["host_sha256"])
        checked(
            files.original_marker_absent()
            and not (batch / "closeout_uncertain.json").exists(),
            "Host needs inspection",
        )
        guard.hold(batch / "registration.json", digest=sha(canonical(claim)))
        prep = strict_json((batch / "preflight.json").read_bytes())
        guard.hold(batch / "preflight.json", digest=claim["preflight_sha256"])
        checked(
            prep["power_ac"] is True and files.clear_census(prep["host_before"]),
            "Recorded preflight invalid",
        )
        for name, identity in prep["materials"].items():
            guard.hold(
                Path(name), fingerprint=identity, protected=Path(name) in PROTECTED
            )
        guard.hold(
            RESERVATION / "run4_forensic_copy.hsc", fingerprint=prep["copy_identity"]
        )
        data = {}
        for name in (
            "verified_closeout",
            "closeout",
            "host_finish",
            "owner_exit",
            "publication_observation",
        ):
            r = batch / (name + ".json")
            identity = guard.hold(r)
            data[name] = (strict_json(r.read_bytes()), identity)
        verified, vi = data["verified_closeout"]
        closing, ci = data["closeout"]
        finish, fi = data["host_finish"]
        owner, _ = data["owner_exit"]
        code = owner["observed_supervisor_exit"]
        proof = terminal_proof(batch, claim, code, refs, guard, files)
        checked(
            all(
                all(v.get(k) == a for k, a in claim.items())
                for v in (verified, closing, finish)
            )
            and all(verified.get(k) == v for k, v in proof.items())
            and files.clear_census(verified["host_after"])
            and all(
                v["inclusive_limit_s"] == OUTER_LIMIT
                for v in (verified, closing, finish)
            )
            and closing["original_marker_removed"] is True
            and closing["requires_matching_host_exit_and_owner_receipt"] is True
            and closing["child_exit"] == code
            and closing["child_purpose_met"] is proof["purpose_met"]
            and closing["verified_receipt"] == vi
            and finish["supervisor_exit"] == code
            and finish["requires_matching_owner_exit"] is True
            and finish["closeout"] == ci
            and owner["host_finish_sha256"] == fi["sha256"],
            "Terminal receipt, identity, actual exit or custody differs",
        )
        times = [
            verified["verified_elapsed_s"],
            closing["elapsed_at_absence_s"],
            finish["elapsed_after_verified_publication_s"],
            owner["elapsed_at_supervisor_exit_s"],
        ]
        checked(
            all(within_budget(t) for t in times) and times == sorted(times),
            "Terminal receipt chronology differs",
        )
        names = list(batch.glob("owner_commit_*"))
        checked(len(names) == 1, "Expected exactly one closed owner publication")
        guard.hold(names[0])
        owner, clocks = read_owner_publication(batch, claim)
        return {
            "verified": True,
            "run": 5,
            "registration_uuid": claim["registration_uuid"],
            "child_exit": code,
            "diagnostic_complete": proof["purpose_met"],
            "accepted_base": False,
            "timing": clocks,
            "log_dir": str(batch),
        }


def main(args):
    # Every native route requires a separately approved, digest-bound personal paste.
    try:
        if args == ["--audit"]:
            print(json.dumps(audit()), flush=True)
            return 0
        if len(args) == 5 and args[0] == "--host-launch" and args[3] == "--owner-start":
            return supervisor(float(args[4]), args[1], args[2])
        if len(args) == 4 and args[0] == "--registered-child":
            return child_entry(
                sys.stdin.buffer.readline(70).decode("ascii").strip(),
                float(args[3]),
                args[1],
                args[2],
            )
        return int(diag.Exit.CONFIGURATION)
    except (Exception, KeyboardInterrupt) as error:
        print(
            f"Run 5 requires inspection: {type(error).__name__}: {error}",
            file=sys.stderr,
            flush=True,
        )
        return int(
            error.code if isinstance(error, diag.DiagnosticStop) else diag.Exit.CLEANUP
        )
