"""Process identity, exclusive records, absolute stage clocks and private Run 2a RPC."""

from __future__ import annotations

import contextlib
import ctypes
import hashlib
import json
import math
import os
import re
import stat
import threading
from pathlib import Path
from uuid import uuid4


class Refused(RuntimeError):
    pass


def need(condition, message):
    if not condition:
        raise Refused(message)


def raw(value):
    return json.dumps(
        value, ensure_ascii=True, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("ascii")


def parse(data):
    def distinct(pairs):
        result = dict(pairs)
        need(len(result) == len(pairs), "Duplicate JSON field")
        return result

    def invalid(value):
        raise Refused("Invalid numeric JSON value " + value)

    return json.loads(
        data.decode("utf-8-sig"), object_pairs_hook=distinct, parse_constant=invalid
    )


def sha(data):
    return hashlib.sha256(data).hexdigest()


def same(first, second):
    """JSON booleans or floating numbers cannot stand in for an authenticated integer."""
    return raw(first) == raw(second)


def digest_string(value):
    return isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value) is not None


def safe(path):
    path = Path(path)
    need(
        path.is_absolute() and path == path.resolve() and ".." not in path.parts,
        f"Redirected path {path}",
    )
    need(
        path.name.casefold()
        not in {
            ".env",
            "probe11_cs4_oracle.hsc",
            "probe16_cs4_oracle.hsc",
            "probe11_cs4_oracle.json",
            "probe16_cs4_oracle.json",
        },
        "Protected original",
    )
    for part in (*reversed(path.parents), path):
        try:
            meta = part.lstat()
        except FileNotFoundError:
            continue
        need(
            not stat.S_ISLNK(meta.st_mode)
            and not (getattr(meta, "st_file_attributes", 0) & 1024),
            f"Reparse point {part}",
        )
        if stat.S_ISREG(meta.st_mode):
            need(meta.st_nlink == 1, f"File has another link {part}")
    return path


@contextlib.contextmanager
def read_handle(path, owner_created=False):
    """Read immutable data under deny-write/delete; personally held records permit creator access."""
    import _winapi
    import msvcrt

    path = safe(path)
    handle = _winapi.CreateFile(
        str(path),
        _winapi.GENERIC_READ,
        7 if owner_created else 1,
        0,
        _winapi.OPEN_EXISTING,
        0,
        0,
    )
    try:
        descriptor = msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY)
    except BaseException:
        _winapi.CloseHandle(handle)
        raise
    with os.fdopen(descriptor, "rb") as stream:
        need(
            os.path.samestat(os.fstat(descriptor), safe(path).stat()),
            f"Replaced {path}",
        )
        yield stream


def identity(stream):
    st = os.fstat(stream.fileno())
    return {
        "device": st.st_dev,
        "file_id": st.st_ino,
        "size": st.st_size,
        "mtime_ns": st.st_mtime_ns,
    }


class Custody:
    """Canonical handles remain held until the personal reader acknowledges its independently opened handles."""

    def __init__(self):
        self.stack = contextlib.ExitStack()
        self.rows = {}
        self.streams = {}

    def hold(self, path, *, expected=None, digest=None):
        path = safe(path)
        if path not in self.streams:
            stable = self.stack.enter_context(read_handle(path))
            ident = identity(stable)
            stable.seek(0)
            h = hashlib.file_digest(stable, "sha256").hexdigest()
            need(
                ident == identity(stable) and ident["file_id"] > 0,
                f"Unstable file {path}",
            )
            self.streams[path] = stable
            self.rows[path] = {"path": str(path), **ident, "sha256": h}
        row = self.rows[path]
        if expected is not None:
            need(
                all(
                    expected.get(k) == row[k]
                    for k in ("device", "file_id", "size", "mtime_ns", "sha256")
                ),
                f"Wrong file identity or bytes {path}",
            )
        if digest is not None:
            need(row["sha256"] == digest, f"Wrong digest {path}")
        return row

    def bytes(self, path):
        self.hold(path)
        stream = self.streams[path]
        stream.seek(0)
        return stream.read()

    def close(self):
        self.stack.close()


def publish(path, data, guard=None):
    """Publish immutable bytes atomically. Windows rename refuses an existing destination."""
    path = safe(path)
    need(not path.exists(), f"Occupied {path}")
    scratch = path.with_name("." + path.name + "." + uuid4().hex + ".pending")
    scratch = safe(scratch)
    if guard:
        guard()
    with scratch.open("xb") as stream:
        if guard:
            guard()
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    if guard:
        guard()
    if os.name == "nt":
        os.rename(scratch, path)
    else:
        # Also keep no-replace semantics in platform-independent stand-ins.
        os.link(scratch, path)
        scratch.unlink()
    result = sha(data)
    if guard:
        guard()
    return result


def document(path, value, guard=None):
    return publish(path, raw(value) + b"\n", guard)


class Journal:
    def __init__(self, path):
        self.file = safe(path).open("xb")

    def write(self, value):
        self.file.write(raw(value) + b"\n")
        self.file.flush()
        os.fsync(self.file.fileno())

    def close(self):
        self.file.close()


def read_journal(data):
    if not data:
        return []
    need(data.endswith(b"\n"), "Truncated journal")
    return [parse(line) for line in data.splitlines()]


# Mirrors X95's reviewed worksheet. Assert equality to the imported science table on admission.
TOP = dict(
    preflight=155,
    route_a_custody=120,
    start=582,
    producer_open=330,
    build=4940,
    producer_close=120,
    saved_custody=120,
    reopen=330,
    reopened_endpoint=650,
    move_held=120,
    move_release=330,
    move_reads=360,
    restore_held=120,
    restore_release=330,
    restore_reads=360,
    reopened_close=120,
    quit=580,
    postflight=155,
)
INNER = dict(
    d0_recheck=120,
    baseline=120,
    hot=330,
    return_=330,
    producer_endpoint=120,
    producer_c31=120,
    producer_evidence=50,
    reopen_endpoint=360,
    reopen_controls=120,
    reopen_c31=120,
    reopen_evidence=50,
)
INNER["return"] = INNER.pop("return_")
CHILDREN = {
    "build": (
        "d0_recheck",
        "baseline",
        "hot",
        "return",
        "producer_endpoint",
        "producer_c31",
        "producer_evidence",
    ),
    "reopened_endpoint": (
        "reopen_endpoint",
        "reopen_controls",
        "reopen_c31",
        "reopen_evidence",
    ),
}


class Stages:
    """Both sides of a transition must be observed within the outgoing window."""

    def __init__(self, origin, clock, emit):
        self.origin, self.clock, self.emit = origin, clock, emit
        self.main, self.inclusive = origin + 10022, origin + 10272
        self.stack = []
        self.top = []
        self.inner = []
        self.last = self.main
        self.failed_at = None
        self.register("preflight", self.main, origin=origin)

    @property
    def limit(self):
        return self.stack[-1][2] if self.stack else self.last

    def check(self, extra=None):
        end = self.limit
        if extra is not None:
            need(
                type(extra) in (float, int) and math.isfinite(extra),
                "Missing absolute deadline",
            )
            end = min(end, extra)
        now = self.clock()
        cutoff = min(end, self.main)
        if now >= cutoff:
            self.failed_at = (
                cutoff if self.failed_at is None else min(self.failed_at, cutoff)
            )
        need(
            self.failed_at is None and self.origin <= now < cutoff,
            "Private stage deadline or lease expired",
        )
        return now

    def register(self, name, handoff, origin=None):
        now = self.check(handoff)
        if self.stack:
            remaining = CHILDREN.get(self.stack[0][0], ())[len(self.inner) :]
            need(
                len(self.stack) == 1 and remaining and remaining[0] == name,
                f"Unexpected nested stage {name}",
            )
            self.inner.append(name)
            width = INNER[name]
        else:
            need(
                list(TOP)[len(self.top) : len(self.top) + 1] == [name],
                f"Stage reordered or repeated {name}",
            )
            self.top.append(name)
            self.inner = []
            width = TOP[name]
        begun = now if origin is None else origin
        stop = min(self.stack[-1][2] if self.stack else self.main, begun + width)
        self.stack.append((name, begun, stop))
        self.emit("enter", name, begun, stop, now)
        self.check(min(handoff, stop))
        return stop

    def leave(self, name):
        now = self.check()
        need(self.stack and self.stack[-1][0] == name, f"Unmatched leave {name}")
        if len(self.stack) == 1:
            need(
                tuple(self.inner) == CHILDREN.get(name, ()),
                f"Unfinished nested stages of {name}",
            )
        _, begun, stop = self.stack[-1]
        self.emit("leave", name, begun, stop, now)
        self.check(stop)
        self.stack.pop()
        if not self.stack:
            self.last = stop

    def fail(self, earlier=None):
        now = self.clock()
        if earlier is not None:
            need(
                type(earlier) in (float, int)
                and math.isfinite(earlier)
                and self.origin <= earlier <= now,
                "Unusable original failure timestamp",
            )
        self.failed_at = min(
            now,
            self.limit,
            self.main,
            self.failed_at if self.failed_at is not None else now,
            earlier if earlier is not None else now,
        )
        return self.failed_at, min(self.inclusive, self.failed_at + 250)


class Windows:
    """Keep the original kernel process/job handles, including across exit and PID reuse."""

    LOOK = 0x1000 | 0x100000
    TERMINATE = 1
    DUP = 0x40

    def __init__(self):
        from ctypes import wintypes as w

        need(os.name == "nt", "Windows host required")
        self.k = ctypes.WinDLL("kernel32", use_last_error=True)
        H, D, P = w.HANDLE, w.DWORD, ctypes.POINTER
        signatures = {
            "OpenProcess": (H, [D, w.BOOL, D]),
            "GetCurrentProcess": (H, []),
            "GetProcessId": (D, [H]),
            "WaitForSingleObject": (D, [H, D]),
            "GetExitCodeProcess": (w.BOOL, [H, P(D)]),
            "GetProcessTimes": (
                w.BOOL,
                [
                    H,
                    P(ctypes.c_uint64),
                    P(ctypes.c_uint64),
                    P(ctypes.c_uint64),
                    P(ctypes.c_uint64),
                ],
            ),
            "QueryFullProcessImageNameW": (w.BOOL, [H, D, w.LPWSTR, P(D)]),
            "CloseHandle": (w.BOOL, [H]),
            "CreateJobObjectW": (H, [H, w.LPCWSTR]),
            "OpenJobObjectW": (H, [D, w.BOOL, w.LPCWSTR]),
            "AssignProcessToJobObject": (w.BOOL, [H, H]),
            "IsProcessInJob": (w.BOOL, [H, H, P(w.BOOL)]),
            "QueryInformationJobObject": (w.BOOL, [H, ctypes.c_int, H, D, P(D)]),
            "TerminateProcess": (w.BOOL, [H, w.UINT]),
            "DuplicateHandle": (w.BOOL, [H, H, H, P(H), D, w.BOOL, D]),
            "QueryPerformanceFrequency": (w.BOOL, [P(ctypes.c_int64)]),
            "QueryPerformanceCounter": (w.BOOL, [P(ctypes.c_int64)]),
        }
        for name, (ret, args) in signatures.items():
            fn = getattr(self.k, name)
            fn.restype, fn.argtypes = ret, args

    def call(self, name, *args):
        result = getattr(self.k, name)(*args)
        if not result:
            raise ctypes.WinError(ctypes.get_last_error())
        return result

    def clock(self, name):
        value = ctypes.c_int64()
        self.call(name, ctypes.byref(value))
        return value.value

    def census(self, image_name):
        """Read-only Toolhelp census for emergency disposition; unknown processes never gain control rights."""
        from ctypes import wintypes as w

        class ProcessEntry(ctypes.Structure):
            _fields_ = [
                ("dwSize", w.DWORD),
                ("cntUsage", w.DWORD),
                ("pid", w.DWORD),
                ("heap", ctypes.c_size_t),
                ("module", w.DWORD),
                ("threads", w.DWORD),
                ("parent", w.DWORD),
                ("priority", w.LONG),
                ("flags", w.DWORD),
                ("image", w.WCHAR * 260),
            ]

        self.k.CreateToolhelp32Snapshot.argtypes = [w.DWORD, w.DWORD]
        self.k.CreateToolhelp32Snapshot.restype = w.HANDLE
        for name in ("Process32FirstW", "Process32NextW"):
            fn = getattr(self.k, name)
            fn.argtypes, fn.restype = [w.HANDLE, ctypes.POINTER(ProcessEntry)], w.BOOL
        h = self.k.CreateToolhelp32Snapshot(2, 0)
        if h in (None, ctypes.c_void_p(-1).value):
            raise ctypes.WinError(ctypes.get_last_error())
        processes = []
        try:
            row = ProcessEntry()
            row.dwSize = ctypes.sizeof(row)
            good = self.k.Process32FirstW(h, ctypes.byref(row))
            while good:
                if row.image.casefold() == image_name.casefold():
                    processes.append({"pid": row.pid, "threads": row.threads})
                good = self.k.Process32NextW(h, ctypes.byref(row))
            if ctypes.get_last_error() != 18:
                raise ctypes.WinError(ctypes.get_last_error())
            return {
                "listed": sorted(x["pid"] for x in processes),
                "ended": sorted(x["pid"] for x in processes if not x["threads"]),
                "running": sorted(x["pid"] for x in processes if x["threads"]),
                "unreadable": [],
                "error": None,
            }
        finally:
            self.call("CloseHandle", h)

    def open(self, pid, rights):
        need(type(pid) is int and pid > 0, "Invalid process ID")
        return self.call("OpenProcess", rights, False, pid)

    def metadata(self, h):
        born, end, kernel, user = (ctypes.c_uint64() for _ in range(4))
        self.call(
            "GetProcessTimes", h, *(ctypes.byref(v) for v in (born, end, kernel, user))
        )
        length = ctypes.c_ulong(32768)
        image = ctypes.create_unicode_buffer(length.value)
        self.call("QueryFullProcessImageNameW", h, 0, image, ctypes.byref(length))
        return self.call("GetProcessId", h), born.value, Path(image.value)

    def exit(self, h):
        waited = self.k.WaitForSingleObject(h, 0)
        if waited == 258:
            return None
        need(waited == 0, f"Process signal failed ({waited})")
        code = ctypes.c_ulong()
        self.call("GetExitCodeProcess", h, ctypes.byref(code))
        return code.value

    def job(self, name):
        ctypes.set_last_error(0)
        h = self.call("CreateJobObjectW", None, name)
        if ctypes.get_last_error() == 183:
            self.call("CloseHandle", h)
            raise Refused("Private job already exists")
        return h

    def member(self, process, job):
        value = ctypes.c_int()
        self.call("IsProcessInJob", process, job, ctypes.byref(value))
        return bool(value.value)

    def open_job(self, name):
        return self.call("OpenJobObjectW", 4, False, name)

    def active(self, job):
        class Accounting(ctypes.Structure):
            _fields_ = [
                (key, ctypes.c_int64)
                for key in (
                    "total_user",
                    "total_kernel",
                    "period_user",
                    "period_kernel",
                )
            ] + [
                (key, ctypes.c_ulong)
                for key in ("faults", "all_processes", "active_processes", "terminated")
            ]

        body, size = Accounting(), ctypes.c_ulong()
        self.call(
            "QueryInformationJobObject",
            job,
            1,
            ctypes.byref(body),
            ctypes.sizeof(body),
            ctypes.byref(size),
        )
        need(size.value == ctypes.sizeof(body), "Incomplete job accounting")
        return body.active_processes

    def duplicate(self, process, owner):
        value = ctypes.c_void_p()
        self.call(
            "DuplicateHandle",
            self.k.GetCurrentProcess(),
            process,
            owner,
            ctypes.byref(value),
            self.LOOK | self.TERMINATE,
            False,
            0,
        )
        return value.value


class ChildControl:
    """Ordered JSON frames on the inherited private child pipes; G1 timers use the same lock."""

    def __init__(self, reader, writer, binding):
        self.reader, self.writer, self.binding = reader, writer, binding
        self.sequence = 0
        self.lock = threading.RLock()

    def rpc(self, op, *args):
        with self.lock:
            self.sequence += 1
            frame = {**self.binding, "n": self.sequence, "op": op, "args": list(args)}
            self.writer.write(raw(frame) + b"\n")
            self.writer.flush()
            reply = parse(self.reader.readline())
            need(
                set(reply) == {"n", "cookie", "ok", "value"}
                and type(reply["n"]) is int
                and reply["n"] == self.sequence
                and reply["cookie"] == self.binding["cookie"],
                "Private reply does not match request",
            )
            if reply["ok"] is not True:
                raise Refused(str(reply["value"]))
            return reply["value"]

    def admit(self, role):
        return self.rpc("admit", role)

    def check(self, registration_uuid, role):
        return self.rpc("check", registration_uuid, role)

    def generation(self, registration_uuid, pid, birth):
        return self.rpc("generation", registration_uuid, pid, birth)

    def ended(self, registration_uuid, pid, birth):
        return self.rpc("ended", registration_uuid, pid, birth)

    def science(self, name, record):
        return self.rpc("science", name, record)

    def record(self, name, record):
        return self.rpc("record", name, record)

    @contextlib.contextmanager
    def stage(self, name, session, *, handoff_cutoff):
        cutoff = self.rpc("enter", name, handoff_cutoff)
        try:
            yield cutoff
        except BaseException:
            # The original failure is reported by the worker; never arm a new stage on unwind.
            raise
        else:
            self.rpc("leave", name)
