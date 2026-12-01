"""One-use host for the Run 6 freshly built, persisted cs4 D1 acceptance attempt.

The host is inert on import. Only the independently pinned owner launch may
activate a session. Shared file, process and timer primitives are loaded from
their exact frozen bytes without dispatching either historical driver.
"""

from __future__ import annotations

import contextlib
import datetime as dt
import functools
import hashlib
import importlib
import importlib.abc
import importlib.util
import json
import math
import os
import re
import secrets
import shutil
import stat
import subprocess
import sys
import threading
import time
import types
import uuid
from enum import IntEnum
from pathlib import Path

HOST = Path(__file__).resolve()
HERE = HOST.parent
ROOT = HERE.parents[1]
DRIVER = HERE / "hysys_cs4_run6_conditioned_d1.py"
SESSION = ROOT / "sketch2sim/optim/hysys/session.py"
RUN_ROOT = ROOT / "runs/m1_cs4"
RESERVATION = RUN_ROOT / "run6"
LOG_ROOT = Path("C:/work/S2S_codex_work/runs")
MARKER = Path(
    "C:/Users/haoch/AppData/Local/Claude-Data/claude_pzs8sxrjxfjjc/side-session-notes/local_32b3db0d-3163-4422-8584-e6563abb5390/HYSYS_RUN_IN_PROGRESS.md"
)
INTERPRETER = ROOT / ".venv/Scripts/python.exe"
BASE_PYTHON = Path(r"C:\Users\haoch\AppData\Local\Python\pythoncore-3.13-64\python.exe")
VENV_CONFIG = ROOT / ".venv/pyvenv.cfg"
PROFILE = "run6-cs4-d1-conditioned-persistence-v1"
D0 = RUN_ROOT / "d0/20261128T223211Z-aa7563"
FIXTURES = ROOT / "tests/optim/fixtures"
RESULTS = HERE / "results"
OLD_SCIENCE = HERE / "hysys_cs4_run5_recycle_diagnostic.py"
OLD_HOST = HERE / "hysys_owner_diagnostic_host.py"
OLD_SCIENCE_SHA = "ce5c5a21df0853d97e141a1cb98098394492afcb4177fd722d85e99d7f2be186"
OLD_HOST_SHA = "a85ad3a9fa78933aaebd4a86f1c0bde426554f2ff3a41bc5deb2d2b8554f9866"
P16_NUMERIC = "7e2160c545fc4639c91d114e0982b6bf3a0890fda8aaf3a499f9a6cc6dc4027e"
SESSION_SHA = "f3dc74f3678f29efcc51a2ab7e246aa09798ba1049ba0eef754b935569d780a8"
MATERIALS = {
    "case": (
        D0 / "completed.hsc",
        "1d0309f90da040c129aa1d8cbb02d95675ec804fce34b134bf6a3fa21f6aca20",
    ),
    "d0": (
        D0 / "d0_record.json",
        "b493803617efa96e179033f28e07265d34043b216d957e93650e7ea902a39197",
    ),
    "manifest": (
        FIXTURES / "cs4_inputs/spec_manifest.json",
        "814c500fea14f987134d74ca192b7da24d7f2cfd01ddfc865f7556dbfea07b07",
    ),
    "completion": (
        FIXTURES / "cs4/cs4_completion.json",
        "06ac351393b8538b8b1cc64d71b2a474947a838ecc30fc6b999c3226824312d8",
    ),
    "basis": (
        FIXTURES / "cs4_inputs/design_basis.json",
        "2b8d5a87ea8430353b5fba3948a0001380b7b5df2aac5b1b0e2b34387d00ea4b",
    ),
    "register": (
        FIXTURES / "cs4_inputs/modelling_register.json",
        "67b4ea56fbbfda9eb3839149a4e292ecb59261de201f91ee1495dbe7e9c99f9b",
    ),
    "workbook": (
        ROOT / "logs/codex_work/reviews/run6_registered_inputs/optim_settings.xlsx",
        "7d6eb14088fc4e0a62ca0c52183b52756fe3a8590aa64eda3c300583628973cf",
    ),
    "registry": (
        ROOT / "logs/codex_work/reviews/run6_registered_inputs/hysys_com_facts.json",
        "3b00a545bfb650ee0ea4b411ac6bb3dd07ff6b9519183b8c646a88014c3ec64d",
    ),
    "oracle11": (
        RESULTS / "probe11_cs4_oracle.hsc",
        "e53fc107678c3ff87753acf06b2b65ff5dd0d1a6f9244fba43337fb9245b2b60",
    ),
    "oracle16": (
        RESULTS / "probe16_cs4_oracle.hsc",
        "9d5ee289261abe28edbc5327f8cddb3e477fe4bc6bd982b27445c8744636d048",
    ),
    "oracle_record": (RESULTS / "probe16_cs4_oracle.json", P16_NUMERIC),
    "reference_working": (
        ROOT / "logs/codex_work/scratch/orchestrator_suite/probe16_cs4_oracle.json",
        P16_NUMERIC,
    ),
    "p16_source": (
        HERE / "hysys_cs4_srk_beds_oracle.py",
        "332a3d9b5f3ab216f6f87397f6d174c75ed488af83c4708f80b1e1081b0bb972",
    ),
    "p16_journal": (
        RESULTS / "probe16_20261129_203638.jsonl",
        "5618dbf3f3aabee770090027a6037910d7cd7e8202b0bddcf56cd3b1c4f2bdf2",
    ),
    "run4_source": (
        HERE / "hysys_cs4_run4_d1.py",
        "a1dca53c36df0b9119540cefc64e3f56265a2a1039533f0613f11cb09430e8f0",
    ),
    "run5_source": (OLD_SCIENCE, OLD_SCIENCE_SHA),
    "r5_host": (OLD_HOST, OLD_HOST_SHA),
    "session": (SESSION, SESSION_SHA),
    "processes": (
        SESSION.with_name("processes.py"),
        "3d829044d5bbdeabb07213671a519a6d90dc62a665a782f75ebde403a9a924e1",
    ),
}
SCIENCE_MODULES = {
    "gate": "sketch2sim.optim.gate",
    "reactor": "sketch2sim.optim.reactor",
    "basis_check": "sketch2sim.optim.basis_check",
    "planner": "sketch2sim.optim.specification",
    "executor": "sketch2sim.optim.specification_exec",
}
MATERIALS.update(
    {
        "gate": (
            ROOT / "sketch2sim/optim/gate.py",
            "490ad82c566675e9ad81d2c07c8e1b60d25261f35ba432baf95e192744124b0e",
        ),
        "reactor": (
            ROOT / "sketch2sim/optim/reactor.py",
            "d86d6a7bb5455046633dc81b1f4de43e7921deac5dcd234c3ef8c810c683e943",
        ),
        "basis_check": (
            ROOT / "sketch2sim/optim/basis_check.py",
            "cb7b32e47c0b6dc940636cf0e13e969b985188f5cd899a76c9c8f4e9f20e1227",
        ),
    }
)
PROTECTED_KEYS = {"oracle11", "oracle16", "oracle_record"}
GATE_READ_COUNT = 181
GATE_SIGNATURES_SHA256 = (
    "edda3aedb711ce9e95f5e329445f6f96efa765933f97fe2de303f8982da15d62"
)
D1_OUTPUTS = (
    "d1_record.json",
    "gate_record.json",
    "match_report.json",
    "spec_manifest.json",
)
INTERPRETER_PINS = {
    INTERPRETER: "4e67d9e9a3673aa7b6219f1280d5ec3f1b6c0d5bd98ea8688c72d0cb7582d664",
    BASE_PYTHON: "7c2fc2b303a4ee3cc14cc17b47bc6e8bca98c78792edd123b846a560da44b203",
    VENV_CONFIG: "0ee173c892eaee50a6d9110a5ac73ff89dec299a12aafbb048b1f1795a7295b9",
}

# Only the final, reviewed material and the owner's separate limit approval release the launcher.
SCIENCE_SHA = "ef210572c1aff8818faf4ce36138e2c9634683c4599817d96d0fa0da38da8d99"
PLANNER_SHA = "a67dd3b2f825790b05eefc2f0f71af82b3390cc7d8eef04fa1bef9250008f2ef"
EXECUTOR_SHA = "7e6d696ddc8b3b7981b1cc0afa8c6349792f763258a7e59b689d5bbf9f08a776"
APPROVED_LIMIT = 8532

# Nested science stages draw from the respective parent allocation; never count them twice.
PRODUCER_BLOCKS = {
    "d0_recheck": 120,
    "ordinary_d1": 3630,
    "condition_return_read": 120,
    "baseline": 120,
    "hot": 330,
    "return": 330,
    "producer_c31": 120,
    "producer_endpoint": 120,
    "producer_evidence": 50,
}
REOPENED_BLOCKS = {
    "reopen_endpoint": 360,
    "reopen_c31": 120,
    "reopen_controls": 120,
    "reopen_evidence": 50,
}
STAGES = {
    "preflight": 155,
    "startup": 582,
    "open_producer": 330,
    "producer": sum(PRODUCER_BLOCKS.values()),
    "close_producer": 120,
    "persistence_copy": 120,
    "open_reopened": 330,
    "reopened": sum(REOPENED_BLOCKS.values()),
    "close_reopened": 120,
    "quit": 580,
    "postflight": 155,
}
MAIN_LIMIT = sum(STAGES.values()) + 200
KILL_ALLOWANCE, CENSUS_ALLOWANCE, REPORT_ALLOWANCE = 120, 120, 10
OUTER_LIMIT = MAIN_LIMIT + KILL_ALLOWANCE + CENSUS_ALLOWANCE + REPORT_ALLOWANCE
SUBSTAGES = {
    k: v
    for k, v in {**PRODUCER_BLOCKS, **REOPENED_BLOCKS}.items()
    if k not in ("ordinary_d1", "condition_return_read")
}
STAGE_LIMITS = {**STAGES, **SUBSTAGES}


class Exit(IntEnum):
    ACCEPTED = 0
    CLEANUP = 1
    CONFIGURATION = 2
    WATCHDOG = 3
    START_REFUSED = 4
    INPUT = 5
    INTEGRITY = 6
    GATE = 7
    DEADLINE = 8
    PROTOCOL = 9
    INCOMPLETE = 10
    MISMATCH = 11


class Refusal(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def require(ok, message, code=Exit.INTEGRITY):
    if not ok:
        raise Refusal(code, message)


def digest(body):
    return hashlib.sha256(body).hexdigest()


def canonical(value):
    return (
        json.dumps(
            value,
            allow_nan=False,
            sort_keys=True,
            ensure_ascii=True,
            separators=(",", ":"),
        )
        + "\n"
    ).encode("ascii")


def same_json(left, right):
    """Compare the actual JSON types, values and nested fields on both sides."""
    return canonical(left) == canonical(right)


def strict_json(body):
    def pairs(items):
        out = dict(items)
        if len(out) != len(items):
            raise ValueError("Duplicate JSON member")
        return out

    def invalid(item):
        raise ValueError("Nonfinite JSON number " + item)

    return json.loads(body, object_pairs_hook=pairs, parse_constant=invalid)


def new_record(path, value):
    with path.open("xb") as target:
        target.write(canonical(value))
        target.flush()
        os.fsync(target.fileno())


def signed_module(path, expected, name, **bindings):
    body = path.read_bytes()
    require(digest(body) == expected, f"Source differs: {path}")
    module = types.ModuleType(name)
    module.__file__ = str(path)
    module.__dict__.update(bindings)
    sys.modules[name] = module
    try:
        exec(compile(body, str(path), "exec"), module.__dict__)
    except BaseException:
        del sys.modules[name]
        raise
    return module


@functools.lru_cache(maxsize=1)
def frozen():
    science = signed_module(OLD_SCIENCE, OLD_SCIENCE_SHA, "_run6_verified_r5_science")
    return signed_module(
        OLD_HOST, OLD_HOST_SHA, "_run6_verified_shared_host", _signed_science=science
    )


def files():
    return frozen().generic_io()


def run_claim_path():
    return LOG_ROOT / "x2_run6_attempt.json"


def unexpired(end, clock=time.monotonic):
    require(clock() < end, "Operating deadline reached", Exit.WATCHDOG)


@contextlib.contextmanager
def bootstrap_cutoff(deadline):
    """Price initial material reads before loading the frozen timer library."""
    now = time.monotonic()
    if not finite(deadline) or now >= deadline:
        raise RegisteredDeadline(deadline)
    alarm = threading.Timer(deadline - now, os._exit, (int(Exit.WATCHDOG),))
    alarm.daemon = True
    alarm.start()
    try:
        yield
    finally:
        alarm.cancel()
        if time.monotonic() >= deadline:
            raise RegisteredDeadline(deadline)


def check_release(driver_sha, host_sha):
    require(
        APPROVED_LIMIT == OUTER_LIMIT and type(APPROVED_LIMIT) is int,
        "Run 6's proposed bound has not been approved",
        Exit.CONFIGURATION,
    )
    for expected in (SCIENCE_SHA, PLANNER_SHA, EXECUTOR_SHA, host_sha):
        require(
            type(expected) is str and re.fullmatch("[0-9a-f]{64}", expected),
            "Final reviewed material is missing",
            Exit.CONFIGURATION,
        )
    require(
        driver_sha == SCIENCE_SHA
        and digest(HOST.read_bytes()) == host_sha
        and digest(DRIVER.read_bytes()) == SCIENCE_SHA,
        "Reviewed run sources changed",
    )


def held_material(guard, script_sha, host_sha, *, historical_inputs=None):
    entries = {
        **MATERIALS,
        "host": (HOST, host_sha),
        "science": (DRIVER, script_sha),
        "planner": (ROOT / "sketch2sim/optim/specification.py", PLANNER_SHA),
        "executor": (ROOT / "sketch2sim/optim/specification_exec.py", EXECUTOR_SHA),
    }
    result = {}
    for name, (path, pin) in entries.items():
        require(
            type(pin) is str and re.fullmatch("[0-9a-f]{64}", pin),
            f"Missing pin: {name}",
        )
        if historical_inputs is not None and name in SCIENCE_MODULES:
            original = historical_inputs[name]
            require(
                original["path"] == str(path) and original["sha256"] == pin,
                "Historical source registration differs",
            )
            require(
                all(
                    type(original[k]) is int
                    for k in ("device", "file_id", "size", "mtime_ns")
                )
                and original["size"] > 0,
                "Historical source fingerprint is malformed",
            )
            result[name] = {**fingerprint(original), "path": str(path)}
        else:
            result[name] = {
                "path": str(path),
                **guard.hold(path, digest=pin, protected=name in PROTECTED_KEYS),
            }
    for path, pin in INTERPRETER_PINS.items():
        guard.hold(path, digest=pin)
    require(
        file_key(result["oracle_record"]) != file_key(result["reference_working"]),
        "The working numerical reference aliases the protected original",
    )
    return result


def source_archive(name):
    return (
        RESERVATION
        / "registered_sources"
        / (SCIENCE_MODULES[name].rsplit(".", 1)[-1] + ".py")
    )


def copy_science_sources(inputs, guard):
    files().registration_path(RESERVATION / "registered_sources").mkdir()
    return {
        key: duplicate_locked(
            Path(inputs[key]["path"]),
            source_archive(key),
            fingerprint(inputs[key]),
            guard,
        )
        for key in SCIENCE_MODULES
    }


def source_manifest(prep):
    require(
        set(prep["source_copies"]) == set(SCIENCE_MODULES),
        "Incomplete registered program sources",
    )
    result = {}
    for key, name in SCIENCE_MODULES.items():
        original, copy = prep["inputs"][key], prep["source_copies"][key]
        require(
            original["sha256"] == copy["sha256"]
            and original["size"] == copy["size"] > 0
            and file_key(original) != file_key(copy),
            "Source copy aliases or differs from its original",
        )
        result[key] = {
            "module": name,
            "import_path": original["path"],
            "archive_path": str(source_archive(key)),
            "sha256": copy["sha256"],
            "archive_identity": copy,
        }
    require(
        len({file_key(r["archive_identity"]) for r in result.values()}) == len(result),
        "Two program modules share an archive object",
    )
    return result


class RegisteredModules(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    """Compile the actual registered bytes at their canonical resource-relative module paths."""

    def __init__(self, manifest, guard):
        self.entries = {}
        for row in manifest.values():
            archive = Path(row["archive_path"])
            guard.hold(
                archive, fingerprint=row["archive_identity"], digest=row["sha256"]
            )
            body = archive.read_bytes()
            require(
                digest(body) == row["sha256"],
                "Archived Python source changed at consumption",
            )
            self.entries[row["module"]] = (row, body)

    def find_spec(self, fullname, path=None, target=None):
        if fullname not in self.entries:
            return None
        row, _ = self.entries[fullname]
        return importlib.util.spec_from_file_location(
            fullname, row["import_path"], loader=self
        )

    def create_module(self, spec):
        return None

    def exec_module(self, module):
        row, body = self.entries[module.__name__]
        require(
            module.__spec__.loader is self and module.__file__ == row["import_path"],
            "Python selected an unregistered scientific module",
        )
        exec(compile(body, row["import_path"], "exec"), module.__dict__)
        module.__run6_source__ = (row["archive_path"], row["sha256"])


@contextlib.contextmanager
def bound_scientific_modules(prep, guard):
    manifest = source_manifest(prep)
    loader = RegisteredModules(manifest, guard)
    for item in manifest.values():
        prior = sys.modules.get(item["module"])
        require(
            prior is None
            or (
                isinstance(getattr(prior, "__loader__", None), RegisteredModules)
                and getattr(prior, "__run6_source__", None)
                == (item["archive_path"], item["sha256"])
            ),
            "A scientific module was already imported outside the signed source set: "
            + item["module"],
        )
    sys.meta_path.insert(0, loader)
    try:
        for item in manifest.values():
            mod = importlib.import_module(item["module"])
            parent_name, sep, leaf = item["module"].rpartition(".")
            require(
                not sep or vars(sys.modules[parent_name]).get(leaf) is mod,
                "Package exposes a different scientific module",
            )
            require(
                isinstance(mod.__loader__, RegisteredModules)
                and mod.__file__ == item["import_path"]
                and getattr(mod, "__run6_source__", None)
                == (item["archive_path"], item["sha256"]),
                "Consumed scientific source does not match the registered bytes",
            )
        yield manifest
    finally:
        sys.meta_path.remove(loader)
        # One CLI process does one job. Test callers and repeat audits can reuse
        # only proven modules; drop ours from their package as well as sys.modules.
        for name in reversed(tuple(loader.entries)):
            mod = sys.modules.get(name)
            if mod is not None and getattr(mod, "__loader__", None) is loader:
                parent_name, _, leaf = name.rpartition(".")
                parent = sys.modules.get(parent_name)
                if parent is not None and vars(parent).get(leaf) is mod:
                    delattr(parent, leaf)
                del sys.modules[name]


def file_key(identity):
    return identity["device"], identity["file_id"]


def duplicate_locked(source, destination, original, guard):
    """Copy held bytes to a fresh inode and deny mutation through the second Open."""
    io = files()
    source, destination = (io.registration_path(p) for p in (source, destination))
    guard.hold(source, fingerprint=original)
    with source.open("rb") as src, destination.open("xb") as dst:
        shutil.copyfileobj(src, dst)
        dst.flush()
        os.fsync(dst.fileno())
    new = guard.hold(destination, digest=original["sha256"])
    require(
        file_key(new) != file_key(original) and new["size"] == original["size"] > 0,
        "Private copy is empty, aliases the original, or differs",
    )
    return dict(new)


def paths_for_claim(claim):
    io = files()
    require(
        type(claim["run"]) is int and claim["run"] == 6 and claim["profile"] == PROFILE,
        "Claim identifies another procedure",
    )
    ident = claim["registration_uuid"]
    require(str(uuid.UUID(ident, version=4)) == ident, "Invalid registration UUID")
    batch = io.registration_path(claim["log_dir"])
    require(
        batch.parent == io.registration_path(LOG_ROOT)
        and re.fullmatch(r"x2_run6_[0-9]{8}T[0-9]{9}", batch.name),
        "Wrong audit folder",
    )
    run_id = claim["d1_run_id"]
    require(re.fullmatch(r"[0-9]{8}T[0-9]{6}Z-[a-f0-9]{6}", run_id), "Wrong D1 ID")
    require(
        claim["source_case_sha256"] == MATERIALS["case"][1]
        and claim["record_sha256"] == P16_NUMERIC
        and claim["session_source_sha256"] == SESSION_SHA,
        "Claim lost its source registration",
    )
    return batch


def native_science(script_sha):
    module = signed_module(DRIVER, script_sha, "_run6_registered_science")
    require(module.PROFILE == PROFILE, "Wrong scientific profile")
    return module


def bound_context(claim, prep, phase, opened, source):
    opened_path = RESERVATION / (
        "d0_copy.hsc" if phase == "producer" else "persistence/reopen_check.hsc"
    )
    return {
        "registration_uuid": claim["registration_uuid"],
        "profile": PROFILE,
        "phase": phase,
        "attempt_dir": str(RESERVATION),
        "d1_run_id": claim["d1_run_id"],
        "d1_dir": str(RUN_ROOT / "d1" / claim["d1_run_id"]),
        "opened_path": str(opened_path),
        "open_identity": dict(opened),
        "source_case_identity": dict(source),
        "materials": prep["inputs"],
        "reference_copy": str(RESERVATION / "probe16_reference.json"),
    }


def origin_fields(context):
    return {
        name: context[name]
        for name in (
            "registration_uuid",
            "profile",
            "phase",
            "d1_run_id",
            "d1_dir",
            "opened_path",
            "open_identity",
        )
    }


def valid_endpoint(science, report, context):
    require(
        isinstance(report, dict)
        and all(
            k in report and same_json(report[k], v)
            for k, v in origin_fields(context).items()
        ),
        "Endpoint does not bind this registered Open",
        Exit.INCOMPLETE,
    )
    try:
        outcome = science.verify_endpoint(
            report, phase=context["phase"], context=context
        )
    except Exception as error:
        raise Refusal(Exit.INCOMPLETE, f"Endpoint evidence invalid: {error}") from error
    require(
        outcome in ("matched", "mismatch"),
        "Endpoint verification incomplete",
        Exit.INCOMPLETE,
    )
    return outcome


def fingerprint(record):
    return {
        key: record[key] for key in ("device", "file_id", "size", "mtime_ns", "sha256")
    }


def isolated(value):
    """Separate callback inputs and returned evidence from the host's own recorded values."""
    return strict_json(canonical(value))


class Journal:
    def __init__(self, path, begun, registration):
        self.stream = path.open("xb")
        self.begun = begun
        self.registration = registration
        self.lock = threading.Lock()
        self.exits = []

    def add(self, who, step, record):
        value = frozen().diag.numeric_state(record)
        with self.lock:
            self.stream.write(
                canonical(
                    {
                        "run": 6,
                        "registration_uuid": self.registration,
                        "t_s": time.monotonic() - self.begun,
                        "channel": who,
                        "step": step,
                        "record": value,
                    }
                )
            )
            self.stream.flush()
            os.fsync(self.stream.fileno())
            if who == "session" and step == "exit":
                self.exits.append(value)

    def host(self, step, record):
        self.add("host", step, record)

    def science(self, step, record):
        self.add("science", step, record)

    def session(self, step, record):
        self.add("session", step, record)


def record_error(error, fallback):
    value = getattr(error, "code", None)
    if type(value) is int or isinstance(value, IntEnum):
        try:
            code = Exit(value)
            if code not in (Exit.ACCEPTED, Exit.MISMATCH):
                return code
        except ValueError:
            pass
    return {"SessionTimeout": Exit.DEADLINE, "StartRefused": Exit.START_REFUSED}.get(
        type(error).__name__, fallback
    )


def canonical_case_identity(case, *, com=None):
    """Hold this case's controlling IUnknown while its Open handle is live.

    Use pywin32's own dispatch member, bypassing vendor-property lookup. COM
    identity resides on the controlling IUnknown, including across distinct
    Python Dispatch wrappers. The retained interface keeps that identity alive.
    """
    if com is None:
        import pythoncom as com

    ptr = (
        case
        if isinstance(case, com.TypeIIDs[com.IID_IDispatch])
        else object.__getattribute__(case, "_oleobj_")
    )
    require(
        isinstance(ptr, com.TypeIIDs[com.IID_IDispatch]),
        "Open did not return a pywin32 dispatch",
    )
    unknown = ptr.QueryInterface(com.IID_IUnknown)
    require(
        isinstance(unknown, com.TypeIIDs[com.IID_IUnknown]),
        "Could not authenticate the opened COM identity",
    )
    return unknown


def verify_open(session, case, expected, owner):
    require(
        case is not None and session.case is case and session.case_path == expected,
        "Returned case and authenticated Open differ",
    )
    require(
        (session.own_pid, session.own_started) == owner,
        "The registered process changed",
    )


def perform(session, science, claim, prep, batch, guard, journal, stage):
    """Use one registered process and two independently authenticated Opens."""

    io = files()
    reports = {}
    opens, closes = [], []
    evidence = {
        "run": 6,
        "registration_uuid": claim["registration_uuid"],
        "profile": PROFILE,
        "opens": opens,
        "closes": closes,
        "reports": reports,
        "owner": None,
        "errors": [],
    }
    d1 = RUN_ROOT / "d1" / claim["d1_run_id"]
    saved = d1 / "base.hsc"
    owner = None
    open_phase = None
    close_attempted = set()
    first_identity = None
    code = Exit.INCOMPLETE
    fallback = Exit.INTEGRITY

    def close(phase, verify_files=None):
        close_attempted.add(phase)
        with stage("close_" + phase, session):
            require(
                (session.own_pid, session.own_started) == owner,
                "Cannot close a different session",
            )
            require(session.case is not None, "No acquired case to close", Exit.CLEANUP)
            try:
                session.close()
            except Exception as error:
                raise Refusal(
                    Exit.CLEANUP, f"{phase} Close(False) failed: {error}"
                ) from error
            require(
                session.case is None,
                "Close(False) did not release the case handle",
                Exit.CLEANUP,
            )
            row = {"phase": phase, "path": opens[-1]["path"], "save": False}
            closes.append(row)
            journal.host("case_closed", row)
            if verify_files is not None:
                verify_files()

    def phase_report(phase, ctx):
        nonlocal fallback, first_identity
        path = io.registration_path(ctx["opened_path"])
        with stage("open_" + phase, session):
            require(
                session.case is None
                and (session.own_pid, session.own_started) == owner,
                "A different case or process was already active",
            )
            expected = dict(ctx["open_identity"])
            guard.hold(path, fingerprint=expected)
            require(
                same_json(io.file_custody(path)[0], expected),
                "Private case changed at Open",
            )
            row = {
                "phase": phase,
                "path": str(path),
                "identity": expected,
                "owner": list(owner),
            }
            opens.append(row)
            journal.host("open_requested", row)
            case = session.open(path)
            verify_open(session, case, path, owner)
            observed_identity = canonical_case_identity(case)
            if phase == "producer":
                first_identity = observed_identity
            else:
                require(
                    first_identity is not None and first_identity != observed_identity,
                    "Saved-case Open reused the producer's controlling IUnknown",
                )
                first_identity = None
            del observed_identity
            row["returned"] = True
            row["dispatch_identity"] = (
                "anchored_IUnknown" if phase == "producer" else "distinct_IUnknown"
            )
            journal.host("open_acquired", row)
        fallback = Exit.PROTOCOL
        with stage(phase, session):
            observe = (
                science.build_open_case
                if phase == "producer"
                else science.check_open_saved_case
            )
            returned = observe(
                session, context=isolated(ctx), log=journal.science, stage=stage
            )
            fallback = Exit.INCOMPLETE
            report = isolated(returned)
            verify_open(session, case, path, owner)
            outcome = valid_endpoint(science, report, isolated(ctx))
            if phase == "producer":
                require(
                    str(saved) == report.get("saved_case_path") and saved.is_file(),
                    "The checked producer did not save the registered D1 output",
                    Exit.INCOMPLETE,
                )
                evidence["d1_outputs"] = {
                    name: dict(guard.hold(d1 / name)) for name in D1_OUTPUTS
                }
                evidence["produced_at_return"] = io.file_custody(
                    saved, distinct_from=(path,)
                )[0]
                require(
                    evidence["produced_at_return"]["sha256"]
                    == report.get("saved_case_sha256"),
                    "The producer report does not authenticate the created bytes",
                )
            target = batch / (phase + "_report.json")
            new_record(target, report)
            identity = guard.hold(target, digest=digest(canonical(report)))
            rec = {
                "phase": phase,
                "identity": identity,
                "result": outcome,
                "opened_identity": dict(ctx["open_identity"]),
            }
            reports[phase] = rec
            journal.host("endpoint_checked", rec)
        fallback = Exit.INTEGRITY
        return report

    try:
        require(
            science.PROFILE == PROFILE and not io.registration_path(d1).exists(),
            "D1 destination already exists or the science profile differs",
            Exit.CONFIGURATION,
        )
        fallback = Exit.START_REFUSED
        with stage("startup", None):
            session.start()
            current = session.own_pid, session.own_started
            require(
                all(type(n) is int and n > 0 for n in current),
                "Aspen ownership unverified",
                Exit.START_REFUSED,
            )
            owner = current
            evidence["owner"] = list(owner)
            journal.host("session_owned", evidence["owner"])
        fallback = Exit.INTEGRITY
        ctx = bound_context(
            claim,
            prep,
            "producer",
            prep["copy_identity"],
            fingerprint(prep["inputs"]["case"]),
        )
        open_phase = "producer"
        producer_report = phase_report(open_phase, ctx)
        before_close = evidence["produced_at_return"]
        close(open_phase)
        open_phase = None
        with stage("persistence_copy", None):
            saved_id = guard.hold(
                saved,
                fingerprint=before_close,
                digest=producer_report["saved_case_sha256"],
            )
            require(
                saved_id["size"] > 0
                and file_key(saved_id) != file_key(prep["inputs"]["case"]),
                "Saved base aliases the registered D0 or is empty",
            )
            parent = io.registration_path(RESERVATION / "persistence")
            parent.mkdir()
            copy_id = duplicate_locked(
                saved, parent / "reopen_check.hsc", saved_id, guard
            )
            require(
                file_key(copy_id)
                not in (
                    file_key(prep["inputs"]["case"]),
                    file_key(prep["copy_identity"]),
                ),
                "Reopen path aliases a D0 input",
            )
            evidence["saved_identity"] = dict(saved_id)
            evidence["reopen_identity"] = dict(copy_id)
            journal.host(
                "saved_copy", {"source": str(saved), "saved": saved_id, "copy": copy_id}
            )
        ctx = bound_context(claim, prep, "reopened", copy_id, saved_id)
        open_phase = "reopened"
        phase_report(open_phase, ctx)

        def verify_closed_bytes():
            require(
                same_json(io.file_custody(saved)[0], saved_id)
                and same_json(
                    io.file_custody(Path(ctx["opened_path"]), distinct_from=(saved,))[
                        0
                    ],
                    copy_id,
                ),
                "Persistence source or copy changed after the second Close",
            )

        close(open_phase, verify_closed_bytes)
        open_phase = None
        code = (
            Exit.MISMATCH
            if any(r["result"] == "mismatch" for r in reports.values())
            else Exit.ACCEPTED
        )
    except Exception as error:
        code = record_error(error, fallback)
        evidence["errors"].append(
            {"code": int(code), "type": type(error).__name__, "message": str(error)}
        )
        journal.host("failure", evidence["errors"][-1])
    finally:
        first_identity = None
        if owner is not None:
            try:
                if (
                    open_phase
                    and open_phase not in close_attempted
                    and session.case is not None
                ):
                    close(open_phase)
            except Exception as error:
                code = Exit.CLEANUP
                evidence["errors"].append({"stage": "close", "message": str(error)})
            try:
                with stage("quit", None):
                    require(
                        (session.own_pid, session.own_started) == owner,
                        "Cleanup does not own this running process",
                        Exit.CLEANUP,
                    )
                    journal.host(
                        "shutdown_requested", {"pid": owner[0], "started": owner[1]}
                    )
                    session.quit()
                    require(
                        session.own_pid is None
                        and session.own_started is None
                        and any(
                            r.get("pid") == owner[0]
                            and not r.get("error")
                            and (r.get("quit") is True or r.get("killed") is True)
                            for r in journal.exits
                        ),
                        "Native shutdown was not independently confirmed",
                        Exit.CLEANUP,
                    )
                    evidence["session_ended"] = True
            except Exception as error:
                code = Exit.CLEANUP
                evidence["errors"].append({"stage": "quit", "message": str(error)})
        evidence["verified_shutdown"] = (
            owner is not None
            and evidence.get("session_ended") is True
            and [r["phase"] for r in opens if r.get("returned") is True]
            == [r["phase"] for r in closes]
            and all(r.get("returned") is True for r in opens)
        )
    if code in (Exit.ACCEPTED, Exit.MISMATCH) and not evidence["verified_shutdown"]:
        code = Exit.CLEANUP
    evidence["exit_code"] = int(code)
    return code, evidence


class RegisteredDeadline(Refusal):
    def __init__(self, boundary):
        super().__init__(
            Exit.WATCHDOG,
            "Registered deadline or authenticated cleanup interval expired",
        )
        self.operation_end = boundary


class Stages:
    def __init__(self, batch, claim, owner_session, journal, clock=time.monotonic):
        self.batch, self.claim, self.session = batch, claim, owner_session
        self.journal, self.clock = journal, clock
        self.main_end = claim["started_monotonic"] + MAIN_LIMIT
        self.stack = []
        self.seen = set()
        self.emergency_lock = threading.Lock()

    def emergency(self, name):
        if not self.emergency_lock.acquire(blocking=False):
            return
        pid, started = self.session.own_pid, self.session.own_started
        authenticated = all(type(n) is int and n > 0 for n in (pid, started))
        killed = False
        try:
            if authenticated:
                killed = self.session._kill(pid, started)
        finally:
            try:
                new_record(
                    self.batch / "emergency.json",
                    {
                        "registration_uuid": self.claim["registration_uuid"],
                        "stage": name,
                        "pid": pid,
                        "started": started,
                        "termination_acknowledged_or_gone": killed,
                        "unverified_process_left_untouched": not authenticated,
                    },
                )
            finally:
                os._exit(int(Exit.WATCHDOG))

    @contextlib.contextmanager
    def enter(self, name, session=None):
        require(
            name in STAGE_LIMITS and name not in self.seen,
            f"Unknown or repeated stage {name}",
        )
        parent = self.stack[-1] if self.stack else None
        if name in SUBSTAGES:
            expected = "producer" if name in PRODUCER_BLOCKS else "reopened"
            require(parent and parent["stage"] == expected, f"Misplaced {name} stage")
        else:
            require(parent is None, "Top-level stage is nested")
        self.seen.add(name)
        begun = self.clock()
        end = min(
            begun + STAGE_LIMITS[name], parent["deadline"] if parent else self.main_end
        )
        if name == "startup":
            unexpired(self.claim["started_monotonic"] + STAGES["preflight"], self.clock)
        unexpired(end, self.clock)
        record = {
            "registration_uuid": self.claim["registration_uuid"],
            "stage": name,
            "parent": parent["stage"] if parent else None,
            "begun": begun,
            "deadline": end,
        }
        self.stack.append(record)
        with files().wall_stage(
            name,
            end - self.clock(),
            self.emergency,
            stop_before_dispatch=True,
            absolute_cutoff=end,
        ):
            disposition = "returned"
            try:
                frozen().publish_handshake(
                    self.batch / ("stage_" + name + ".json"), record
                )
                self.journal.host("enter", record)
                unexpired(end, self.clock)
                yield
            except BaseException:
                disposition = "raised"
                raise
            finally:
                unexpired(end, self.clock)
                completion = {
                    **record,
                    "completed": self.clock(),
                    "disposition": disposition,
                }
                require(
                    completion["completed"] < end,
                    "Late stage completion",
                    Exit.WATCHDOG,
                )
                frozen().publish_handshake(
                    self.batch / ("returned_" + name + ".json"), completion
                )
                self.journal.host("leave", completion)
                self.stack.pop()


def finite(value):
    return type(value) in (int, float) and math.isfinite(value)


def checked_stage_start(record, name, claim, now, phases):
    begun = claim["started_monotonic"]
    require(
        record["registration_uuid"] == claim["registration_uuid"]
        and record["stage"] == name
        and finite(record["begun"])
        and begun <= record["begun"] <= now,
        "Invalid recorded stage start",
    )
    if name == "startup":
        require(
            record["begun"] < begun + STAGES["preflight"],
            "Native startup began after preflight",
        )
    if name in SUBSTAGES:
        parent_name = "producer" if name in PRODUCER_BLOCKS else "reopened"
        parent = phases.get(parent_name)
        require(
            record.get("parent") == parent_name
            and parent is not None
            and parent["begun"] <= record["begun"] < parent["deadline"],
            "Invalid nested clock origin",
        )
        limit = parent["deadline"]
    else:
        require(record.get("parent") is None, "Unexpected stage parent")
        limit = begun + MAIN_LIMIT
    require(
        finite(record.get("deadline"))
        and record["deadline"] == min(record["begun"] + STAGE_LIMITS[name], limit),
        "Recorded stage extended its clock",
    )


def checked_completion(record, completion, observed=None):
    require(
        all(same_json(completion.get(k), v) for k, v in record.items())
        and completion.get("disposition") in ("returned", "raised")
        and finite(completion.get("completed"))
        and record["begun"] <= completion["completed"] < record["deadline"]
        and (observed is None or completion["completed"] <= observed),
        "Missing or late stage completion",
        Exit.WATCHDOG,
    )


def bounded_error(error, cutoff):
    error.operation_end = min(cutoff, getattr(error, "operation_end", cutoff))
    return error


def monitor_child(child, batch, claim, clock=time.monotonic, *, handoff=None):
    begun = claim["started_monotonic"]
    main = begun + MAIN_LIMIT
    started, returned = {}, set()
    post = post_end = expired = None

    def cutoff():
        deadlines = [
            main,
            *(r["deadline"] for k, r in started.items() if k not in returned),
        ]
        if handoff is not None and "startup" not in started:
            deadlines.append(begun + STAGES["preflight"])
        if post_end is not None:
            deadlines.append(post_end)
        if expired is not None:
            deadlines.append(expired)
        return min(deadlines)

    def inspect():
        nonlocal expired, post, post_end
        for name in STAGE_LIMITS:
            if name in ("preflight", "postflight") or name in returned:
                continue
            path = batch / ("stage_" + name + ".json")
            if name not in started and path.exists():
                row = strict_json(path.read_bytes())
                # A nested receipt may be published between our scans of its parent and itself.
                parent = (
                    ("producer" if name in PRODUCER_BLOCKS else "reopened")
                    if name in SUBSTAGES
                    else None
                )
                if parent is not None and parent not in started:
                    outer = strict_json(
                        (batch / ("stage_" + parent + ".json")).read_bytes()
                    )
                    checked_stage_start(outer, parent, claim, clock(), started)
                    started[parent] = outer
                checked_stage_start(row, name, claim, clock(), started)
                started[name] = row
            if name in started:
                done = batch / ("returned_" + name + ".json")
                if done.exists():
                    completion = strict_json(done.read_bytes())
                    checked_completion(started[name], completion, clock())
                    returned.add(name)
        path = batch / "postflight_started.json"
        if post is None and path.exists():
            row = strict_json(path.read_bytes())
            require(
                row["registration_uuid"] == claim["registration_uuid"]
                and finite(row["monotonic"])
                and begun <= row["monotonic"] <= clock(),
                "Invalid published postflight start",
            )
            post = row
            post_end = min(main, post["monotonic"] + STAGES["postflight"])
            if handoff is not None:
                handoff.update(record=post, deadline=post_end)
        end = cutoff()
        now = clock()
        if now >= end:
            expired = min(end, expired) if expired is not None else end
        # Child may use 110 s to terminate positively owned Aspen; 10 s remain for Python reap.
        latest = end + KILL_ALLOWANCE - 10
        if post_end is not None:
            latest = min(post_end, latest)
        if now >= latest:
            raise RegisteredDeadline(end)
        return latest

    try:
        while True:
            latest = inspect()
            try:
                result = child.wait(timeout=max(0, min(0.25, latest - clock())))
            except subprocess.TimeoutExpired:
                continue
            except (Exception, KeyboardInterrupt) as wait_error:
                # Discover a newly published phase before assigning the failed wait its cutoff.
                try:
                    inspect()
                except (Exception, KeyboardInterrupt) as scan_error:
                    bounded_error(
                        wait_error, getattr(scan_error, "operation_end", cutoff())
                    )
                raise
            inspect()
            if expired is not None:
                raise RegisteredDeadline(expired)
            require(
                handoff is None or post is not None,
                "Child exited without a postflight handoff",
            )
            return result
    except (Exception, KeyboardInterrupt) as error:
        raise bounded_error(error, min(clock(), cutoff()))


def read_locked(path, guard, expected=None):
    identity = guard.hold(path, fingerprint=expected)
    payload = path.read_bytes()
    require(digest(payload) == identity["sha256"], "Locked evidence changed")
    return strict_json(payload), identity


def verify_stage_records(batch, claim, post_origin, guard, complete):
    """Bind every entered clock, including raised stages, to the owner's original clock."""
    rows, proofs = {}, {}
    for name in STAGE_LIMITS:
        if name in ("preflight", "postflight"):
            continue
        p = batch / ("stage_" + name + ".json")
        q = batch / ("returned_" + name + ".json")
        if not p.exists():
            require(not q.exists() and not complete, "Missing entered stage " + name)
            continue
        entered, a = read_locked(p, guard)
        checked_stage_start(
            entered, name, claim, post_origin, {n: v[0] for n, v in rows.items()}
        )
        done, b = read_locked(q, guard)
        checked_completion(entered, done)
        require(
            done["completed"] <= post_origin
            and (not complete or done["disposition"] == "returned"),
            "Raised or unordered stage on a completed path",
        )
        rows[name] = entered, done
        proofs[p.name], proofs[q.name] = a, b
    for name, (entered, done) in rows.items():
        if name in SUBSTAGES:
            parent = rows[entered["parent"]]
            require(
                done["completed"] <= parent[1]["completed"],
                "Child callback outlived its parent",
            )
    prior = claim["started_monotonic"]
    for name in STAGES:
        if name in rows:
            entered, done = rows[name]
            require(prior <= entered["begun"], "Top-level native stages overlap")
            prior = done["completed"]
    if "startup" in rows:
        require(
            rows["startup"][0]["begun"]
            < claim["started_monotonic"] + STAGES["preflight"],
            "Native startup began after preflight",
        )
    return proofs


def check_terminal_journal(lines, claim, prep, result, code):
    require(
        lines
        and all(
            type(e.get("run")) is int
            and e["run"] == 6
            and e.get("registration_uuid") == claim["registration_uuid"]
            and e.get("channel") in ("host", "session", "science")
            and finite(e.get("t_s"))
            for e in lines
        ),
        "Journal identity differs",
    )
    stamps = [e["t_s"] for e in lines]
    require(
        stamps == sorted(stamps) and 0 <= stamps[0] and stamps[-1] < MAIN_LIMIT,
        "Journal clock differs",
    )
    host = [(e["step"], e["record"]) for e in lines if e["channel"] == "host"]

    def selected(name):
        return [r for step, r in host if step == name]

    # Session events are emitted by the independently bound process/session
    # adapter. Scientific log messages have a separate channel.
    stack = []
    opened = []
    for entry in lines:
        channel, label, row = entry["channel"], entry["step"], entry["record"]
        if channel == "host" and label == "enter":
            stack.append(row["stage"])
        elif channel == "host" and label == "leave":
            require(
                stack and stack.pop() == row["stage"],
                "Crossed runtime stage in session journal",
            )
        elif channel == "session" and label == "start":
            require(stack == ["startup"], "Unregistered native startup")
        elif channel == "session" and label == "open":
            require(
                len(opened) < 2
                and stack == [["open_producer"], ["open_reopened"]][len(opened)],
                "Native Open escaped the registered stage",
            )
            opened.append(row["path"])
        elif channel == "session" and label == "save_as":
            require(
                stack and stack[0] == "producer" and len(opened) == 1,
                "SaveAs escaped the producing case",
            )
        elif channel == "session" and label == "exit":
            require(stack == ["quit"], "Native shutdown escaped its deadline")
        elif channel == "session" and label in ("restart", "restart_limit"):
            raise Refusal(Exit.INTEGRITY, "Run 6 permits one native session")
    require(not stack, "Unreturned journal stage")

    require(
        same_json(
            host[-1],
            ["result", {"code": code, "measured_match": code == Exit.ACCEPTED}],
        ),
        "Registered result disagrees with the actual child",
    )
    owner = result.get("owner")
    require(
        isinstance(owner, list)
        and len(owner) == 2
        and all(type(n) is int and n > 0 for n in owner),
        "Unable to verify a native owner",
    )
    require(
        same_json(selected("session_owned"), [owner])
        and same_json(
            selected("shutdown_requested"), [{"pid": owner[0], "started": owner[1]}]
        ),
        "Shutdown request lost its native process identity",
    )
    starts = [
        e["record"] for e in lines if e["channel"] == "session" and e["step"] == "start"
    ]
    require(
        len(starts) == 1
        and starts[0].get("pid") == owner[0]
        and starts[0].get("started") == owner[1],
        "The native start record does not confirm the host process identity",
    )
    exit_rows = [
        e["record"] for e in lines if e["channel"] == "session" and e["step"] == "exit"
    ]
    require(
        len(exit_rows) == 1
        and exit_rows[0].get("pid") == owner[0]
        and not exit_rows[0].get("error")
        and (exit_rows[0].get("quit") is True or exit_rows[0].get("killed") is True)
        and result.get("verified_shutdown") is True,
        "Unable to verify terminal shutdown and closed cases",
    )
    expected = {"producer": (RESERVATION / "d0_copy.hsc", prep["copy_identity"])}
    if "reopen_identity" in result:
        expected["reopened"] = (
            RESERVATION / "persistence/reopen_check.hsc",
            result["reopen_identity"],
        )
    phases = [r["phase"] for r in result["opens"]]
    require(
        phases in ([], ["producer"], ["producer", "reopened"]),
        "Unexpected or repeated native Open",
    )
    if code in (Exit.ACCEPTED, Exit.MISMATCH):
        require(
            phases == ["producer", "reopened"] and not result.get("errors"),
            "Incomplete two-endpoint path",
        )
    require(
        same_json(selected("case_closed"), result["closes"])
        and [r["phase"] for r in result["closes"]] == phases,
        "Unexpected close sequence",
    )
    requested, acquired = selected("open_requested"), selected("open_acquired")
    session_opens = [
        e["record"].get("path")
        for e in lines
        if e["channel"] == "session" and e["step"] == "open"
    ]
    require(
        len(requested) == len(acquired) == len(session_opens) == len(phases),
        "Missing native open evidence",
    )
    for idx, phase in enumerate(phases):
        path, identity = expected[phase]
        entry = {
            "phase": phase,
            "path": str(path),
            "identity": identity,
            "owner": owner,
        }
        require(
            same_json(requested[idx], entry)
            and same_json(acquired[idx], result["opens"][idx])
            and same_json(
                acquired[idx],
                {
                    **entry,
                    "returned": True,
                    "dispatch_identity": "anchored_IUnknown"
                    if phase == "producer"
                    else "distinct_IUnknown",
                },
            )
            and session_opens[idx] == str(path)
            and same_json(
                result["closes"][idx],
                {"phase": phase, "path": str(path), "save": False},
            ),
            "Case/readback provenance disagrees",
        )
    require(
        same_json(
            selected("endpoint_checked"),
            [result["reports"][name] for name in phases if name in result["reports"]],
        ),
        "Endpoint receipt disagrees with journal",
    )
    saves = [
        e["record"].get("path")
        for e in lines
        if e["channel"] == "session" and e["step"] == "save_as"
    ]
    saved = RUN_ROOT / "d1" / claim["d1_run_id"] / "base.hsc"
    require(
        len(saves) <= 1 and (not saves or saves == [str(saved)]),
        "An unexpected case was saved",
    )
    if "producer" in result["reports"]:
        require(saves == [str(saved)], "The registered producer lacks a native SaveAs")
    if "reopened" in phases:
        require(
            selected("saved_copy")
            == [
                {
                    "source": str(saved),
                    "saved": result["saved_identity"],
                    "copy": result["reopen_identity"],
                }
            ],
            "Missing persistent source/copy evidence",
        )
        # Confirm the concrete ordering including Close(False) before the same-session second Open.
        names = [
            s
            for s, _ in host
            if s in ("open_requested", "open_acquired", "case_closed", "saved_copy")
        ]
        require(
            names
            == [
                "open_requested",
                "open_acquired",
                "case_closed",
                "saved_copy",
                "open_requested",
                "open_acquired",
                "case_closed",
            ],
            "Wrong same-session case sequence",
        )


def verify_scientific_events(lines, phase, context, report, result, sha):
    expected_binding = {
        k: context[k]
        for k in ("registration_uuid", "d1_run_id", "phase", "opened_path")
    }
    prefixes = {
        phase + "_gate_observed": (
            None if phase == "producer" else "reopen_endpoint",
            (),
        ),
        phase + "_survey": (
            "producer_endpoint" if phase == "producer" else "reopen_controls",
            ("survey",),
        ),
        phase + "_c31_observed": (
            "producer_c31" if phase == "producer" else "reopen_c31",
            ("validator_report", "coverage"),
        ),
        phase + "_scientific_verdict": (
            "producer_evidence" if phase == "producer" else "reopen_evidence",
            (),
        ),
    }
    current_open = None
    stack = []
    found = []
    gate_reads = []
    for line in lines:
        who, step, row = line["channel"], line["step"], line["record"]
        if who == "host":
            if step == "open_acquired":
                current_open = row
            elif step == "case_closed":
                current_open = None
            elif step == "enter":
                stack.append(row["stage"])
            elif step == "leave":
                require(
                    stack and stack.pop() == row["stage"],
                    "Journal contains crossed runtime stages",
                )
        elif (
            who == "science"
            and step == "d1"
            and row.get("block") in ("gate", "reopened_gate")
        ):
            # These are direct D1 reader events, independently of the higher-level verdict.
            observed_phase = "producer" if row["block"] == "gate" else "reopened"
            expected_stack = (
                ["producer"]
                if observed_phase == "producer"
                else ["reopened", "reopen_endpoint"]
            )
            require(
                current_open
                and current_open["phase"] == observed_phase
                and stack == expected_stack,
                "Raw D1 gate observation occurred under another case or phase",
            )
            if observed_phase == phase:
                require(
                    current_open["path"] == context["opened_path"]
                    and same_json(current_open["identity"], context["open_identity"])
                    and not found,
                    "Raw D1 gate observation lacks this authenticated Open or precedes no survey",
                )
                gate_reads.append(row)
        elif who == "science" and step in prefixes:
            stage, fields = prefixes[step]
            require(
                current_open
                and current_open["phase"] == phase
                and current_open["path"] == context["opened_path"]
                and same_json(current_open["identity"], context["open_identity"]),
                "Science journal describes another Open",
            )
            require(
                stack == ([phase, stage] if stage else [phase])
                and isinstance(row, dict)
                and all(
                    k in row and same_json(row[k], v)
                    for k, v in expected_binding.items()
                ),
                "Science read occurred under the wrong stage or registration",
            )
            require(
                all(
                    k in row and k in report and same_json(row[k], report[k])
                    for k in fields
                ),
                "Journal survey or C3.1 evidence differs from the report",
            )
            if step.endswith("_gate_observed"):
                signatures = [
                    {k: v for k, v in observed.items() if k not in ("block", "result")}
                    for observed in gate_reads
                ]
                require(
                    type(row.get("gate_read_count")) is int
                    and len(gate_reads) == row["gate_read_count"] == GATE_READ_COUNT
                    and row.get("gate_reads_sha256") == digest(canonical(gate_reads))
                    and digest(canonical(signatures)) == GATE_SIGNATURES_SHA256
                    and same_json(row.get("gate"), report["core"]["gate"]),
                    "Gate summary differs from native rows, signature roster or endpoint gate",
                )
            if step.endswith("_scientific_verdict"):
                require(
                    row.get("result") == result and row.get("report_sha256") == sha,
                    "Journal verdict differs from the registered scientific report",
                )
            found.append(step)
    require(
        found == list(prefixes),
        "Missing, repeated or unordered fresh scientific events",
    )
    require(
        gate_reads and same_json(gate_reads, report.get("gate_reads")),
        "The endpoint's retained D1 gate rows differ from its own Open's chronological native observations",
    )


def terminal_proof(batch, claim, code, science, guard):
    require(
        paths_for_claim(claim) == batch and type(code) is int and code in set(Exit),
        "Unexpected registered exit",
    )
    records = {}
    for name in (
        "registration.json",
        "child_claim.json",
        "preflight.json",
        "activation_ready.json",
        "activation_go.json",
        "postflight_started.json",
        "stdout.txt",
        "stderr.txt",
        "run6.jsonl",
        "consumed_sources.json",
        "measurement.json",
    ):
        expected = (
            digest(canonical(claim))
            if name in ("registration.json", "child_claim.json")
            else None
        )
        if name == "preflight.json":
            expected = claim["preflight_sha256"]
        records[name] = guard.hold(batch / name, digest=expected)
    ready = strict_json((batch / "activation_ready.json").read_bytes())
    require(
        same_json(ready, strict_json((batch / "activation_go.json").read_bytes()))
        and ready.get("registration_uuid") == claim["registration_uuid"]
        and type(ready.get("pid")) is int
        and ready["pid"] > 0
        and ready.get("proof") == claim["handoff_sha256"],
        "Wrong child handoff",
    )
    prep = strict_json((batch / "preflight.json").read_bytes())
    require(
        same_json(
            strict_json((batch / "consumed_sources.json").read_bytes()),
            source_manifest(prep),
        ),
        "The activated child consumed a different source program",
    )
    result = strict_json((batch / "measurement.json").read_bytes())
    require(
        type(result.get("run")) is int
        and result["run"] == 6
        and result.get("registration_uuid") == claim["registration_uuid"]
        and result.get("profile") == PROFILE
        and type(result.get("exit_code")) is int
        and result["exit_code"] == code,
        "Wrong scientific result identity",
    )
    terminal = strict_json((batch / "stdout.txt").read_bytes().splitlines()[-1])
    require(
        same_json(
            terminal,
            {
                "run": 6,
                "registration_uuid": claim["registration_uuid"],
                "log": str(batch),
                "exit_code": code,
            },
        ),
        "Child stdout and process exit differ",
    )
    lines = [
        strict_json(line) for line in (batch / "run6.jsonl").read_bytes().splitlines()
    ]
    check_terminal_journal(lines, claim, prep, result, code)
    post = strict_json((batch / "postflight_started.json").read_bytes())
    require(
        post.get("registration_uuid") == claim["registration_uuid"]
        and finite(post.get("monotonic"))
        and post["monotonic"] == result["postflight_started"]
        and 0 <= post["monotonic"] - claim["started_monotonic"] < MAIN_LIMIT,
        "Wrong terminal clock",
    )
    complete = code in (Exit.ACCEPTED, Exit.MISMATCH)
    stages = verify_stage_records(batch, claim, post["monotonic"], guard, complete)
    d1 = RUN_ROOT / "d1" / claim["d1_run_id"]
    outcomes = {}
    for phase, endpoint in result["reports"].items():
        require(phase in ("producer", "reopened"), "Unknown science endpoint")
        opened = (
            prep["copy_identity"] if phase == "producer" else result["reopen_identity"]
        )
        source = (
            fingerprint(prep["inputs"]["case"])
            if phase == "producer"
            else result["saved_identity"]
        )
        ctx = bound_context(claim, prep, phase, opened, source)
        report, identity = read_locked(
            batch / (phase + "_report.json"), guard, expected=endpoint["identity"]
        )
        outcome = valid_endpoint(science, report, isolated(ctx))
        require(
            endpoint
            == {
                "phase": phase,
                "identity": identity,
                "result": outcome,
                "opened_identity": opened,
            },
            "Changed scientific endpoint",
        )
        require(
            report.get("saved_case_path") == str(d1 / "base.hsc")
            and report.get("saved_case_sha256")
            == guard.hold(d1 / "base.hsc")["sha256"],
            "Scientific endpoint does not bind the saved case bytes",
        )
        records[phase + "_report.json"] = identity
        verify_scientific_events(lines, phase, ctx, report, outcome, identity["sha256"])
        outcomes[phase] = outcome
    if "producer" in outcomes:
        require(
            set(result.get("d1_outputs", {})) == set(D1_OUTPUTS),
            "Incomplete retained D1 evidence manifest",
        )
        for name in D1_OUTPUTS:
            records["d1/" + name] = guard.hold(
                d1 / name, fingerprint=result["d1_outputs"][name]
            )
    if "saved_identity" in result:
        saved = guard.hold(d1 / "base.hsc", fingerprint=result["saved_identity"])
        reopened = guard.hold(
            RESERVATION / "persistence/reopen_check.hsc",
            fingerprint=result["reopen_identity"],
        )
        require(
            saved["sha256"] == reopened["sha256"]
            and len(
                {
                    file_key(saved),
                    file_key(reopened),
                    file_key(prep["copy_identity"]),
                    file_key(prep["inputs"]["case"]),
                }
            )
            == 4,
            "Saved-file persistence custody failed",
        )
    if complete:
        require(
            set(outcomes) == {"producer", "reopened"}
            and (code == Exit.ACCEPTED)
            == all(v == "matched" for v in outcomes.values()),
            "Both scientific outcomes do not support the published exit",
        )
    else:
        require(result.get("errors"), "A non-scientific exit lacks a recorded failure")
    return {
        "child_exit": code,
        "purpose_met": code == Exit.ACCEPTED,
        "scientific_files": records,
        "stage_files": stages,
        "endpoint_outcomes": outcomes,
        "postflight_started": post["monotonic"],
    }


def publish_guarded(path, value, guard):
    new_record(path, value)
    return guard.hold(path, digest=digest(canonical(value)))


def verified_preflight(claim, batch, guard, driver_sha, host_sha, *, historical=False):
    io = files()
    guard.hold(run_claim_path(), digest=digest(canonical(claim)))
    guard.hold(batch / "registration.json", digest=digest(canonical(claim)))
    guard.hold(batch / "preflight.json", digest=claim["preflight_sha256"])
    prep = strict_json((batch / "preflight.json").read_bytes())
    inputs = (
        held_material(guard, driver_sha, host_sha, historical_inputs=prep["inputs"])
        if historical
        else held_material(guard, driver_sha, host_sha)
    )
    for key, row in source_manifest(prep).items():
        guard.hold(
            Path(row["archive_path"]),
            fingerprint=row["archive_identity"],
            digest=inputs[key]["sha256"],
        )
    require(
        same_json(inputs, prep["inputs"])
        and prep["power_ac"] is True
        and io.clear_census(prep["host_before"]),
        "Registered input set or safe host preflight differs",
    )
    copy = guard.hold(
        RESERVATION / "d0_copy.hsc",
        fingerprint=prep["copy_identity"],
        digest=MATERIALS["case"][1],
    )
    ref = guard.hold(
        RESERVATION / "probe16_reference.json",
        fingerprint=prep["reference_identity"],
        digest=P16_NUMERIC,
    )
    require(
        file_key(copy) != file_key(inputs["case"])
        and file_key(ref)
        not in (
            file_key(inputs["reference_working"]),
            file_key(inputs["oracle_record"]),
        ),
        "Registered copies alias their sources",
    )
    return prep


def registered_session(journal):
    # Supply the same authenticated session/process module objects to D1's public
    # exception handlers and the frozen native process table. No COM call at import.
    native = frozen().native_bindings()
    for name in ("processes", "session"):
        key = "sketch2sim.optim.hysys." + name
        require(
            key not in sys.modules or sys.modules[key] is getattr(native, name),
            "A different HYSYS module was loaded before native registration",
        )
        sys.modules[key] = getattr(native, name)
    return native.session.HysysSession(
        processes=frozen().SingleKill(frozen().Run5ProcessTable(timeout_s=20)),
        visible=False,
        log=journal.session,
        start_timeout_s=300,
        quit_wait_s=90,
        kill_wait_s=30,
        pid_wait_s=10,
        poll_s=2,
    )


def child_entry(token, begun, script_sha, host_sha):
    pre_end = begun + STAGES["preflight"]
    with bootstrap_cutoff(pre_end):
        lib = frozen()
        lib.verify_venv_runtime()
        check_release(script_sha, host_sha)
        require(re.fullmatch("[0-9a-f]{64}", token), "Invalid supervisor handoff")
        io = files()
    with (
        lib.hard_cutoff(begun + OUTER_LIMIT, Exit.WATCHDOG),
        contextlib.ExitStack() as stack,
    ):
        guard = io.HeldEvidence(stack)
        with lib.hard_cutoff(pre_end, Exit.WATCHDOG):
            guard.hold(run_claim_path())
            claim = strict_json(run_claim_path().read_bytes())
            batch = paths_for_claim(claim)
            require(
                claim["started_monotonic"] == begun
                and claim["script_sha256"] == script_sha
                and claim["host_sha256"] == host_sha
                and claim["supervisor_pid"] == os.getppid()
                and claim["handoff_sha256"] == digest(token.encode("ascii")),
                "Wrong registered child",
            )
            prep = verified_preflight(claim, batch, guard, script_sha, host_sha)
            with io.windows_file(MARKER, 0x80000000, 7, 3, "rb") as marker:
                require(
                    marker.read() == canonical(claim),
                    "Owner marker does not authenticate child",
                )
            publish_guarded(batch / "child_claim.json", claim, guard)
            journal = Journal(batch / "run6.jsonl", begun, claim["registration_uuid"])
            stack.callback(journal.stream.close)
            session = registered_session(journal)
            consumed = stack.enter_context(bound_scientific_modules(prep, guard))
            publish_guarded(batch / "consumed_sources.json", consumed, guard)
            science = native_science(script_sha)
            ready = {
                "registration_uuid": claim["registration_uuid"],
                "pid": os.getpid(),
                "proof": claim["handoff_sha256"],
            }
            lib.publish_handshake(batch / "activation_ready.json", ready)
            lib.exchange_ready(batch / "activation_go.json", ready, pre_end, io, guard)
        stages = Stages(batch, claim, session, journal)
        with io.wall_stage(
            "main",
            stages.main_end - time.monotonic(),
            stages.emergency,
            stop_before_dispatch=True,
            absolute_cutoff=stages.main_end,
        ):
            code, result = perform(
                session, science, claim, prep, batch, guard, journal, stages.enter
            )
            post = time.monotonic()
            with lib.hard_cutoff(
                min(stages.main_end, post + STAGES["postflight"]), Exit.WATCHDOG
            ):
                lib.publish_handshake(
                    batch / "postflight_started.json",
                    {
                        "registration_uuid": claim["registration_uuid"],
                        "monotonic": post,
                    },
                )
                result["postflight_started"] = post
                journal.host(
                    "result",
                    {"code": int(code), "measured_match": code == Exit.ACCEPTED},
                )
                journal.stream.close()
                new_record(batch / "measurement.json", result)
                print(
                    json.dumps(
                        {
                            "run": 6,
                            "registration_uuid": claim["registration_uuid"],
                            "log": str(batch),
                            "exit_code": int(code),
                        }
                    ),
                    flush=True,
                )
                stack.close()
        return int(code)


def registration(begun, driver_sha, host_sha, stack):
    """Perform every host eligibility check before the first permanent reservation."""
    lib, io = frozen(), files()
    pre_end = begun + STAGES["preflight"]
    guard = io.HeldEvidence(stack)
    require(
        finite(begun) and 0 <= time.monotonic() - begun < STAGES["preflight"],
        "Preflight already elapsed",
    )
    for path in (MARKER, run_claim_path(), RESERVATION):
        require(
            not io.registration_path(path).exists(),
            f"Existing one-use reservation or marker: {path}",
            Exit.CONFIGURATION,
        )
    inputs = held_material(guard, driver_sha, host_sha)
    require(io.host_ac_power(), "Connect the charger before Run 6", Exit.START_REFUSED)
    census = lib.host_census(pre_end - time.monotonic())
    require(io.clear_census(census), "Host census refuses start", Exit.START_REFUSED)
    require(
        shutil.disk_usage(RESERVATION.parent).free
        > 3 * inputs["case"]["size"] + inputs["oracle_record"]["size"]
        and shutil.disk_usage(LOG_ROOT).free > 0,
        "Insufficient disk space for registered materials",
    )
    stamp = dt.datetime.now(dt.timezone.utc)
    run_id = stamp.strftime("%Y%m%dT%H%M%SZ-") + secrets.token_hex(3)
    require(
        not io.registration_path(RUN_ROOT / "d1" / run_id).exists(),
        "D1 output already exists",
    )
    unexpired(pre_end)
    io.registration_path(RESERVATION).mkdir()
    batch = io.registration_path(
        LOG_ROOT / ("x2_run6_" + stamp.strftime("%Y%m%dT%H%M%S%f")[:-3])
    )
    batch.mkdir()
    source, reference = MATERIALS["case"][0], MATERIALS["reference_working"][0]
    copy = duplicate_locked(
        source, RESERVATION / "d0_copy.hsc", fingerprint(inputs["case"]), guard
    )
    ref = duplicate_locked(
        reference,
        RESERVATION / "probe16_reference.json",
        fingerprint(inputs["reference_working"]),
        guard,
    )
    prep = {
        "power_ac": True,
        "host_before": census,
        "inputs": inputs,
        "copy_identity": copy,
        "reference_identity": ref,
    }
    prep["source_copies"] = copy_science_sources(inputs, guard)
    pre_id = publish_guarded(batch / "preflight.json", prep, guard)
    token = secrets.token_hex(32)
    claim = {
        "run": 6,
        "profile": PROFILE,
        "registration_uuid": str(uuid.uuid4()),
        "d1_run_id": run_id,
        "log_dir": str(batch),
        "started_monotonic": begun,
        "supervisor_pid": os.getpid(),
        "handoff_sha256": digest(token.encode("ascii")),
        "script_sha256": driver_sha,
        "host_sha256": host_sha,
        "session_source_sha256": SESSION_SHA,
        "source_case_sha256": inputs["case"]["sha256"],
        "record_sha256": P16_NUMERIC,
        "preflight_sha256": pre_id["sha256"],
    }
    require(paths_for_claim(claim) == batch, "Generated claim is inconsistent")
    publish_guarded(run_claim_path(), claim, guard)
    publish_guarded(batch / "registration.json", claim, guard)
    marker = stack.enter_context(io.windows_file(MARKER, 0xC0010000, 1, 1, "w+b"))
    marker.write(canonical(claim))
    marker.flush()
    os.fsync(marker.fileno())
    marker.seek(0)
    require(
        marker.read() == canonical(claim), "Created marker differs from registration"
    )
    unexpired(pre_end)
    return batch, claim, prep, token, guard, marker


def uncertain(batch, claim, error, child, cap):
    lib = frozen()
    begun = time.monotonic()
    last = min(
        cap,
        getattr(error, "operation_end", begun)
        + KILL_ALLOWANCE
        + CENSUS_ALLOWANCE
        + REPORT_ALLOWANCE,
    )
    python_ended = child is None
    if child is not None:
        try:
            reap_end = min(
                time.monotonic() + 10, last - CENSUS_ALLOWANCE - REPORT_ALLOWANCE
            )
            with lib.hard_cutoff(reap_end, Exit.WATCHDOG):
                if child.poll() is None:
                    child.kill()  # Exact private Python handle created by this supervisor.
                child.wait(timeout=max(0, reap_end - time.monotonic()))
                python_ended = True
        except (OSError, subprocess.TimeoutExpired, RuntimeError, ValueError, Refusal):
            python_ended = False
    after = None
    if batch is not None:
        try:
            end = min(time.monotonic() + CENSUS_ALLOWANCE, last - REPORT_ALLOWANCE)
            unexpired(end)
            with lib.hard_cutoff(end, Exit.WATCHDOG):
                after = lib.host_census(end - time.monotonic())
        except Exception as census_error:
            after = {"error": str(census_error), "may_start": False}
    with lib.hard_cutoff(min(last, time.monotonic() + REPORT_ALLOWANCE), Exit.WATCHDOG):
        if batch is not None:
            try:
                new_record(
                    batch / "closeout_uncertain.json",
                    {
                        "registration": claim,
                        "error": str(error),
                        "host_after": after,
                        "owned_python_exit_observed": python_ended,
                        "host_action": "Inspect the registered log, the original marker and any surviving Aspen process.",
                    },
                )
            except OSError:
                pass
        print("Run 6 needs host inspection: " + str(error), file=sys.stderr, flush=True)
    return int(record_error(error, Exit.CLEANUP))


def supervised(begun, driver_sha, host_sha):
    cap = begun + OUTER_LIMIT
    pre_end = begun + STAGES["preflight"]
    with bootstrap_cutoff(pre_end):
        lib = frozen()
        lib.verify_venv_runtime()
        check_release(driver_sha, host_sha)
        io = files()
    handoff = {}
    failure_cutoff = pre_end
    batch = claim = child = None
    stack = contextlib.ExitStack()
    try:
        with lib.hard_cutoff(pre_end, Exit.WATCHDOG):
            batch, claim, prep, token, guard, marker = registration(
                begun, driver_sha, host_sha, stack
            )
            marker_identity = os.fstat(marker.fileno())
            streams = contextlib.ExitStack()
            stack.callback(streams.close)
            out = streams.enter_context((batch / "stdout.txt").open("xb"))
            err = streams.enter_context((batch / "stderr.txt").open("xb"))
            ids = {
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
                    str(HOST),
                    "--registered-child",
                    driver_sha,
                    host_sha,
                    repr(begun),
                ],
                executable=str(BASE_PYTHON),
                env=lib.venv_launch_environment(),
                stdin=subprocess.PIPE,
                stdout=out,
                stderr=err,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
            child.stdin.write(token.encode("ascii") + b"\n")
            child.stdin.close()
            ready = {
                "registration_uuid": claim["registration_uuid"],
                "pid": child.pid,
                "proof": claim["handoff_sha256"],
            }
            lib.exchange_ready(
                batch / "activation_ready.json", ready, pre_end, io, guard
            )
            unexpired(pre_end)
            lib.publish_handshake(batch / "activation_go.json", ready)
            unexpired(pre_end)
        failure_cutoff = begun + MAIN_LIMIT
        code = monitor_child(child, batch, claim, handoff=handoff)
        post_end = failure_cutoff = handoff["deadline"]
        with lib.hard_cutoff(post_end, Exit.WATCHDOG):
            streams.close()
            for path, identity in ids.items():
                guard.hold(path, fingerprint=identity)
            post, _ = read_locked(batch / "postflight_started.json", guard)
            require(same_json(post, handoff["record"]), "Postflight start changed")
            # The independent replay loads the very same signed science, with no native session.
            stack.enter_context(bound_scientific_modules(prep, guard))
            science = native_science(driver_sha)
            proof = terminal_proof(batch, claim, code, science, guard)
            require(
                proof["postflight_started"] == post["monotonic"],
                "Postflight start changed",
            )
            current = held_material(guard, driver_sha, host_sha)
            require(same_json(current, prep["inputs"]), "Material identity changed")
            for name, original in current.items():
                path = Path(original["path"])
                actual = (
                    {**io.path_id(path), "sha256": io.sha256(path)}
                    if name in PROTECTED_KEYS
                    else io.file_custody(path)[0]
                )
                require(
                    same_json(actual, fingerprint(original)),
                    "Registered input changed: " + name,
                )
            after = lib.host_census(post_end - time.monotonic())
            require(
                io.clear_census(after),
                "Postflight census is not clear",
                Exit.CLEANUP,
            )
            marker.seek(0)
            require(
                marker.read() == canonical(claim)
                and os.path.samestat(
                    marker_identity, io.registration_path(MARKER).stat()
                ),
                "Original marker was replaced",
            )
            verified = {
                **claim,
                **proof,
                "host_after": after,
                "verified_elapsed_s": time.monotonic() - begun,
                "inclusive_limit_s": OUTER_LIMIT,
            }
            vi = publish_guarded(batch / "verified_closeout.json", verified, guard)
            unexpired(post_end)
            io.mark_for_deletion(marker)
            marker.close()
            require(
                io.original_marker_absent()
                and not io.registration_path(MARKER).exists(),
                "Original marker absence unverified",
            )
            closing = {
                **claim,
                "child_exit": code,
                "child_purpose_met": proof["purpose_met"],
                "original_marker_removed": True,
                "verified_receipt": vi,
                "elapsed_at_absence_s": time.monotonic() - begun,
                "inclusive_limit_s": OUTER_LIMIT,
                "requires_matching_host_exit_and_owner_receipt": True,
            }
            ci = publish_guarded(batch / "closeout.json", closing, guard)
            publish_guarded(
                batch / "host_finish.json",
                {
                    **claim,
                    "supervisor_exit": code,
                    "requires_matching_owner_exit": True,
                    "closeout": ci,
                    "elapsed_after_verified_publication_s": time.monotonic() - begun,
                    "inclusive_limit_s": OUTER_LIMIT,
                },
                guard,
            )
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
            stack.close()
        return code
    except (Exception, KeyboardInterrupt) as error:
        error = bounded_error(
            error, min(time.monotonic(), handoff.get("deadline", failure_cutoff))
        )
        try:
            return uncertain(batch, claim, error, child, cap)
        finally:
            emergency_end = min(
                cap,
                error.operation_end
                + KILL_ALLOWANCE
                + CENSUS_ALLOWANCE
                + REPORT_ALLOWANCE,
            )
            with lib.hard_cutoff(emergency_end, Exit.WATCHDOG):
                stack.close()


# Port of Run 5's verified owner-clock protocol; Run 6 has its own identity and release.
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
    io = files()
    proof_path = io.registration_path(batch / "publication_observation.json")
    _, body = io.file_custody(proof_path, payload=True)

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
        or proof["run"] != 6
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
    io = files()
    path = io.registration_path(batch / "owner_exit.json")
    _, raw = io.file_custody(path, payload=True)
    audit = strict_json(raw)
    digest = hashlib.sha256(raw).hexdigest()
    if (
        type(audit.get("run")) is not int
        or audit["run"] != 6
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
        or audit["observed_supervisor_exit"] not in {int(c) for c in Exit}
        or type(audit.get("inclusive_limit_s")) not in (int, float)
        or audit["inclusive_limit_s"] != OUTER_LIMIT
    ):
        raise ValueError("owner did not attest one authentic typed Run 6 exit")
    names = list(batch.glob("owner_commit_*"))
    if len(names) != 1:
        raise ValueError("one exclusive owner publication is required")
    token = io.registration_path(names[0])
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
param([double]$origin, [datetime]$originUtc, [string]$driverHash, [string]$hostHash, [string]$sessionHash, [string]$contractHash, [long]$originTicks, [long]$limit)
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
public static class Run6CommitFileIdentity {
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
function Test-ClosedPublication([long]$birth, [long]$firstUtc, [long]$exitUtcTicks, [long]$sampleUtcTicks,
                               [double]$exitSeconds, [double]$sampleSeconds, [long]$issued, [long]$maxSeconds,
                               [long]$firstQpc, [long]$lastQpc, [long]$freq) {
    if ($freq -le 0 -or $firstQpc -lt 0 -or $lastQpc -lt $firstQpc -or $issued -lt 0 -or $issued -ge $maxSeconds * 1000000L) { return $false }
    $delta = [decimal]$lastQpc - [decimal]$firstQpc
    $issuedSeconds = $issued / 1000000.0
    if ($delta -ge [decimal]$maxSeconds * $freq -or $delta * 1000000 -lt [decimal]$issued * $freq) { return $false }
    if ($firstUtc -le 0 -or $firstUtc -gt $exitUtcTicks -or $exitUtcTicks -gt $sampleUtcTicks -or
        ($sampleUtcTicks - $birth) -ge 10000000L -or $exitSeconds -lt 0 -or $sampleSeconds -lt $exitSeconds -or
        $sampleSeconds -gt $issuedSeconds -or $sampleSeconds -ge $maxSeconds) { return $false }
    $a = ($birth - $firstUtc) / 10000000.0
    $b = $exitSeconds + ($birth - $exitUtcTicks) / 10000000.0
    $c = $sampleSeconds + ($birth - $sampleUtcTicks) / 10000000.0
    $lo = [Math]::Min($a, [Math]::Min($b,$c))
    $hi = [Math]::Max($a, [Math]::Max($b,$c))
    return (($hi - $lo) -lt 1 -and ($lo + 1) -ge $issuedSeconds -and ($hi + 1) -lt $maxSeconds)
}
$end = $origin + $limit
$root = 'C:\work\S2S_codex_work\runs'
$reservation = 'C:\work\Sketch2Simulation_FYR_fork\runs\m1_cs4\run6'
$markerPath = 'C:\Users\haoch\AppData\Local\Claude-Data\claude_pzs8sxrjxfjjc\side-session-notes\local_32b3db0d-3163-4422-8584-e6563abb5390\HYSYS_RUN_IN_PROGRESS.md'
$attempt = Join-Path $root 'x2_run6_attempt.json'

$startText = $origin.ToString('R', [Globalization.CultureInfo]::InvariantCulture)
$python = 'C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe'
$driver = 'C:\work\Sketch2Simulation_FYR_fork\tools\hysys_probes\hysys_cs4_run6_conditioned_d1.py'
$hostSource = 'C:\work\Sketch2Simulation_FYR_fork\tools\hysys_probes\hysys_owner_conditioned_d1_host.py'
$session = 'C:\work\Sketch2Simulation_FYR_fork\sketch2sim\optim\hysys\session.py'
$basePython = 'C:\Users\haoch\AppData\Local\Python\pythoncore-3.13-64\python.exe'
$venvConfig = 'C:\work\Sketch2Simulation_FYR_fork\.venv\pyvenv.cfg'
$runtime = [ordered]@{}
$runtime[$python]='4e67d9e9a3673aa7b6219f1280d5ec3f1b6c0d5bd98ea8688c72d0cb7582d664'
$runtime[$basePython]='7c2fc2b303a4ee3cc14cc17b47bc6e8bca98c78792edd123b846a560da44b203'
$runtime[$venvConfig]='0ee173c892eaee50a6d9110a5ac73ff89dec299a12aafbb048b1f1795a7295b9'

$runArgs = @('-I', '-B', '-X', 'utf8', $hostSource, '--host-launch', $driverHash, $hostHash, '--owner-start')
$contract = (@($python) + $runArgs + @('<monotonic origin>', $driver, $driverHash, $hostSource, $hostHash, $session, $sessionHash, $python, $runtime[$python], $basePython, $runtime[$basePython], $venvConfig, $runtime[$venvConfig], "__PYVENV_LAUNCHER__=$python", "limit=$limit")) -join [char]10
$sha = [Security.Cryptography.SHA256]::Create()
$bytes = [Text.UTF8Encoding]::new($false)
$hex = { param($data) [BitConverter]::ToString($data).Replace('-', '').ToLowerInvariant() }
$driverFile = $hostFile = $sessionFile = $proc = $null
$locks = [Collections.Generic.List[IDisposable]]::new()
$runtimeFiles = [Collections.Generic.List[IDisposable]]::new()
try {
    if ((& $hex $sha.ComputeHash($bytes.GetBytes($contract))) -ne $contractHash) { throw 'Run 6 command material differs.' }
    Import-Module (Join-Path $PSHOME 'Modules/Microsoft.PowerShell.Utility/Microsoft.PowerShell.Utility.psd1') -ErrorAction Stop
    $driverFile = [IO.File]::OpenRead($driver)
    $hostFile = [IO.File]::OpenRead($hostSource)
    if ((Get-FileHash -InputStream $hostFile -Algorithm SHA256).Hash -ne $hostHash) { throw 'Run 6 host source differs.' }
    $sessionFile = [IO.File]::OpenRead($session)
    if ((Get-FileHash -InputStream $driverFile -Algorithm SHA256).Hash -ne $driverHash) { throw 'Run 6 driver differs.' }
    if ((Get-FileHash -InputStream $sessionFile -Algorithm SHA256).Hash -ne $sessionHash) { throw 'Run 6 session ownership source differs.' }
    $info = [Diagnostics.ProcessStartInfo]::new()
    foreach ($item in $runtime.GetEnumerator()) {
        $runtimeFile = [IO.File]::OpenRead([string]$item.Key)
        $runtimeFiles.Add($runtimeFile)
        if ((Get-FileHash -InputStream $runtimeFile -Algorithm SHA256).Hash -ne $item.Value) { throw 'Run 6 runtime differs.' }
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
        throw 'Run 6 reached its deadline. Keep the registration and check the host.'
    }
    $code = [int]$proc.ExitCode
    $observed = & $now
    $exitUtc = [DateTime]::UtcNow
    if (-not [IO.File]::Exists($attempt)) {
        if ([IO.Directory]::Exists($reservation)) {
            throw "UNCERTAIN: Run 6 was reserved at $reservation before registration. Preserve $reservation, $root, and $markerPath. Do not repeat this paste. Report exit $code and this output."
        }
        "UNCERTAIN: No readable permanent registration. Host exit $code. Preserve and check $reservation, $root and $markerPath. Do not repeat the paste. Report this output."
        return
    }
    function Is-JsonInteger($n) { return ($n -is [int] -or $n -is [long]) }
    function Is-FiniteNumber($n) {
        return (((Is-JsonInteger $n) -or $n -is [double] -or $n -is [decimal]) -and
                -not [double]::IsNaN([double]$n) -and -not [double]::IsInfinity([double]$n))
    }
    function Has-Elapsed($n) { return ((Is-FiniteNumber $n) -and $n -ge 0 -and $n -lt $limit) }
    function Has-Budget($n) { return ((Is-FiniteNumber $n) -and $n -eq $limit) }
    function Has-Identity($r) {
        return ($null -ne $r -and (Is-JsonInteger $r.run) -and $r.run -eq 6 -and
                $r.registration_uuid -is [string] -and $r.log_dir -is [string] -and $r.script_sha256 -is [string] -and
                $r.session_source_sha256 -is [string] -and $r.record_sha256 -is [string] -and
                $r.registration_uuid -ceq $claim.registration_uuid -and $r.log_dir -ceq $claim.log_dir -and (Is-JsonInteger $r.supervisor_pid) -and $r.supervisor_pid -eq $proc.Id -and
                $r.script_sha256 -ceq $driverHash -and $r.host_sha256 -ceq $hostHash -and $r.session_source_sha256 -ceq $sessionHash -and
                $r.record_sha256 -ceq '7e2160c545fc4639c91d114e0982b6bf3a0890fda8aaf3a499f9a6cc6dc4027e' -and
                $r.profile -ceq 'run6-cs4-d1-conditioned-persistence-v1' -and
                $r.d1_run_id -is [string] -and $r.d1_run_id -cmatch '^[0-9]{8}T[0-9]{6}Z-[a-f0-9]{6}$' -and $r.d1_run_id -ceq $claim.d1_run_id -and
                $r.source_case_sha256 -ceq '1d0309f90da040c129aa1d8cbb02d95675ec804fce34b134bf6a3fa21f6aca20' -and
                $r.preflight_sha256 -is [string] -and $r.preflight_sha256 -cmatch '^[a-f0-9]{64}$' -and $r.preflight_sha256 -ceq $claim.preflight_sha256 -and
                (Is-FiniteNumber $r.started_monotonic) -and $r.started_monotonic -eq $origin)
    }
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
    if ($leaf -cnotmatch '^x2_run6_[0-9]{8}T[0-9]{9}$' -or $batch -ne (Join-Path $root $leaf)) { throw 'Wrong Run 6 audit folder.' }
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
        (Is-JsonInteger $f.supervisor_exit) -and $code -in @(0,1,2,3,4,5,6,7,8,9,10,11) -and $code -eq $f.supervisor_exit -and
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
    $receipt = [ordered]@{run=6; registration_uuid=$claim.registration_uuid; script_sha256=$driverHash; host_sha256=$hostHash;
        session_source_sha256=$sessionHash; outer_origin_monotonic=$origin; observed_supervisor_exit=$code; elapsed_at_supervisor_exit_s=$exitElapsed;
        audit_sample_elapsed_s=$sampleElapsed; inclusive_limit_s=$limit; outer_origin_utc_ticks=$originUtc.Ticks;
        supervisor_exit_utc_ticks=$exitUtc.Ticks; audit_sample_utc_ticks=$sampleUtc.Ticks; host_finish_sha256=$finish.hash;
        matched_internal_receipts=$matches; clock_mapping_consistent=$clockTrust}
    $payload = $bytes.GetBytes(($receipt | ConvertTo-Json -Compress) + [char]10)
    $auditPath = Join-Path $batch 'owner_exit.json'
    $audit = [IO.FileStream]::new($auditPath, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write, [IO.FileShare]::None, 4096, [IO.FileOptions]::WriteThrough)
    try { $audit.Write($payload,0,$payload.Length); $audit.Flush($true) } finally { $audit.Dispose() }
    $auditHash = & $hex $sha.ComputeHash($payload)
    $reread = Read-Audit $auditPath
    if ($reread.hash -cne $auditHash -or ((& $now) -ge $end)) { throw 'External audit content or timing is uncertain.' }
    "Run 6 supervisor exit $code. Registered log $batch."
    if (-not $matches -or -not $clockTrust -or [IO.File]::Exists((Join-Path $batch 'closeout_uncertain.json'))) {
        throw "UNCERTAIN: Run 6 supervisor exit $code lacks matching complete receipts/clock. Preserve $batch, $attempt and $markerPath. Do not repeat the paste. Report this output."
    }
    if ([IO.Directory]::GetFileSystemEntries($batch, 'owner_commit_*').Length -ne 0) { throw 'A prior external publication exists.' }
    $micros = [long][Math]::Ceiling(1000000 * ((& $now) - $origin))
    if ($micros -lt 0 -or $micros -ge ($limit * 1000000L)) { throw 'No time remains for final audit publication.' }
    # All receipt bytes are durable and verified. Creation of this unique
    # empty name publishes their SHA. Its real NTFS birth time is checked
    # independently; a missing or late name is never accepted.
    $commit = Join-Path $batch ("owner_commit_{0}_{1}.receipt" -f $micros,$auditHash)
    $token = [IO.File]::Open($commit, [IO.FileMode]::CreateNew, [IO.FileAccess]::ReadWrite, [IO.FileShare]::None)
    try { $createdId = [Run6CommitFileIdentity]::Read($token.SafeFileHandle) } finally { $token.Dispose() }
    # Observe the actual, closed commit in this same stopwatch domain. Keep its
    # reopened object locked alongside the registration and owner JSON used above.
    $seen = [IO.File]::OpenRead($commit)
    $locks.Add($seen)
    $seenId = [Run6CommitFileIdentity]::Read($seen.SafeFileHandle)
    $names = [IO.Directory]::GetFileSystemEntries($batch, 'owner_commit_*')
    $birthTicks = [IO.File]::GetCreationTimeUtc($commit).Ticks
    if ($seen.Length -ne 0 -or $seenId -cne $createdId -or $names.Length -ne 1 -or $names[0] -cne $commit -or
        ([IO.File]::GetAttributes($commit) -band [IO.FileAttributes]::ReparsePoint) -ne 0 -or
        $reread.hash -cne $auditHash -or $reread.value.registration_uuid -cne $claim.registration_uuid -or
        $registered.value.registration_uuid -cne $claim.registration_uuid) { throw 'Could not observe the exact registered publication.' }
    $seenTicks = [long](& $ticks)
    $difference = $seenTicks - $originTicks
    $inTime = Test-ClosedPublication $birthTicks $originUtc.Ticks $exitUtc.Ticks $sampleUtc.Ticks $exitElapsed $sampleElapsed $micros $limit $originTicks $seenTicks $frequency
    # Only retrospective local recording follows this observation. Its write or
    # later independent reading can finish after the recorded run endpoint.
    $observation = [ordered]@{run=6; registration_uuid=$claim.registration_uuid; script_sha256=$driverHash; host_sha256=$hostHash;
        session_source_sha256=$sessionHash; owner_exit_sha256=$auditHash; commit_name=[IO.Path]::GetFileName($commit);
        commit_identity=$seenId; commit_birth_utc_ticks=$birthTicks; origin_qpc_ticks=$originTicks;
        observed_qpc_ticks=$seenTicks; qpc_frequency=$frequency; inclusive_limit_s=$limit;
        observed_elapsed_s=($difference / [double]$frequency); observed_in_budget=$inTime}
    $record = $bytes.GetBytes(($observation | ConvertTo-Json -Compress) + [char]10)
    $saved = [IO.FileStream]::new((Join-Path $batch 'publication_observation.json'), [IO.FileMode]::CreateNew,
        [IO.FileAccess]::Write, [IO.FileShare]::None, 4096, [IO.FileOptions]::WriteThrough)
    try { $saved.Write($record,0,$record.Length); $saved.Flush($true) } finally { $saved.Dispose() }
    if (-not $inTime) { throw 'The exact publication was not observed before the approved deadline.' }
    "Run 6 recorded exit $code and the in-budget closed publication. The orchestrator can audit $batch."
} catch {
    Write-Output ("UNCERTAIN: Run 6 has no verified release outcome. Preserve $root, $reservation, $attempt and $markerPath. Do not repeat the paste. Report this output. " + $_.Exception.Message)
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
"""  # END RUN 6 OWNER ROUTINE


OWNER_PASTE = r'''& {
    $originTicks = [Diagnostics.Stopwatch]::GetTimestamp()
    $origin = $originTicks / [double][Diagnostics.Stopwatch]::Frequency
    $utc = [DateTime]::UtcNow
    $ErrorActionPreference = 'Stop'
    $hostSource = '@HOST@'
    $driverHash = '@DRIVER_SHA@'
    $hostHash = '@HOST_SHA@'
    $sessionHash = '@SESSION_SHA@'
    $f = $sha = $null
    try {
        $f = [IO.File]::OpenRead($hostSource)
        $sha = [Security.Cryptography.SHA256]::Create()
        if ([BitConverter]::ToString($sha.ComputeHash($f)).Replace('-', '') -ne $hostHash) { throw 'Run 6 host source differs.' }
        $f.Position = 0
        $text = [IO.StreamReader]::new($f).ReadToEnd()
        $m = [regex]::Matches($text, '(?ms)^OWNER_POWERSHELL = r"""\r?\n(.*?)^"""  # END RUN 6 OWNER ROUTINE\r?$')
        if ($m.Count -ne 1) { throw 'Expected exactly one signed Run 6 owner routine.' }
        $body = $m[0].Groups[1].Value.Replace([string][char]13, '')
        $observed = [BitConverter]::ToString($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes($body))).Replace('-', '')
        if ($observed -ne '@BODY_SHA@') { throw 'Run 6 owner routine differs.' }
        & ([ScriptBlock]::Create($body)) $origin $utc $driverHash $hostHash $sessionHash '@CONTRACT@' $originTicks @LIMIT@
    } finally { if ($null -ne $f) { $f.Dispose() }; if ($null -ne $sha) { $sha.Dispose() } }
}
'''


def owner_material(driver_sha, host_sha):
    """Offline representation of the source- and time-bound personal launch; never execute it here."""
    require(
        all(
            isinstance(pin, str) and re.fullmatch(r"[0-9a-f]{64}", pin)
            for pin in (driver_sha, host_sha)
        ),
        "Expected the checked source digests",
    )
    argv = [
        str(INTERPRETER),
        "-I",
        "-B",
        "-X",
        "utf8",
        str(HOST),
        "--host-launch",
        driver_sha,
        host_sha,
        "--owner-start",
        "<monotonic origin>",
        str(DRIVER),
        driver_sha,
        str(HOST),
        host_sha,
        str(SESSION),
        SESSION_SHA,
    ]
    for path, pin in INTERPRETER_PINS.items():
        argv.extend((str(path), pin))
    argv.extend(("__PYVENV_LAUNCHER__=" + str(INTERPRETER), f"limit={OUTER_LIMIT}"))
    contract = digest("\n".join(argv).encode("utf-8"))
    body = digest(OWNER_POWERSHELL.removeprefix("\n").encode("utf-8"))
    paste = OWNER_PASTE
    for label, value in {
        "HOST": str(HOST),
        "DRIVER_SHA": driver_sha,
        "HOST_SHA": host_sha,
        "SESSION_SHA": SESSION_SHA,
        "CONTRACT": contract,
        "LIMIT": str(OUTER_LIMIT),
        "BODY_SHA": body,
    }.items():
        paste = paste.replace("@" + label + "@", value)
    return {
        "driver": driver_sha,
        "host": host_sha,
        "session": SESSION_SHA,
        "body": body,
        "arguments": contract,
        "limit": OUTER_LIMIT,
        "paste_sha256": digest(paste.encode("utf-8")),
        "paste": paste,
    }


def audit():
    """Read-only reconstruction, with no process, census, session or COM creation."""
    io = files()
    with contextlib.ExitStack() as stack:
        guard = io.HeldEvidence(stack)
        guard.hold(run_claim_path())
        claim = strict_json(run_claim_path().read_bytes())
        batch = paths_for_claim(claim)
        check_release(claim["script_sha256"], claim["host_sha256"])
        prep = verified_preflight(
            claim,
            batch,
            guard,
            claim["script_sha256"],
            claim["host_sha256"],
            historical=True,
        )
        stack.enter_context(bound_scientific_modules(prep, guard))
        require(
            io.original_marker_absent()
            and not (batch / "closeout_uncertain.json").exists(),
            "Run 6 needs host inspection",
        )
        data = {
            name: read_locked(batch / (name + ".json"), guard)
            for name in (
                "verified_closeout",
                "closeout",
                "host_finish",
                "owner_exit",
                "publication_observation",
            )
        }
        verified, vi = data["verified_closeout"]
        closing, ci = data["closeout"]
        finish, fi = data["host_finish"]
        owner, _ = data["owner_exit"]
        code = owner["observed_supervisor_exit"]
        science = native_science(claim["script_sha256"])
        proof = terminal_proof(batch, claim, code, science, guard)
        require(
            all(
                all(k in record and same_json(record[k], v) for k, v in claim.items())
                for record in (verified, closing, finish)
            )
            and all(
                k in verified and same_json(verified[k], v) for k, v in proof.items()
            )
            and io.clear_census(verified["host_after"])
            and all(
                record["inclusive_limit_s"] == OUTER_LIMIT
                for record in (verified, closing, finish)
            )
            and closing["original_marker_removed"] is True
            and closing["requires_matching_host_exit_and_owner_receipt"] is True
            and same_json(closing["child_exit"], code)
            and closing["child_purpose_met"] is proof["purpose_met"]
            and same_json(closing["verified_receipt"], vi)
            and same_json(finish["supervisor_exit"], code)
            and finish["requires_matching_owner_exit"] is True
            and same_json(finish["closeout"], ci)
            and owner["host_finish_sha256"] == fi["sha256"],
            "Terminal custody, process exit or acceptance differs",
        )
        times = [
            verified["verified_elapsed_s"],
            closing["elapsed_at_absence_s"],
            finish["elapsed_after_verified_publication_s"],
            owner["elapsed_at_supervisor_exit_s"],
        ]
        require(
            all(within_budget(t) for t in times) and times == sorted(times),
            "Wrong receipt chronology",
        )
        tokens = list(batch.glob("owner_commit_*"))
        require(len(tokens) == 1, "Expected one exclusive commit token")
        guard.hold(tokens[0])
        owner, clocks = read_owner_publication(batch, claim)
        return {
            "verified": True,
            "run": 6,
            "registration_uuid": claim["registration_uuid"],
            "child_exit": code,
            "accepted_base": proof["purpose_met"],
            "endpoints": proof["endpoint_outcomes"],
            "timing": clocks,
            "log_dir": str(batch),
        }


def main(argv):
    try:
        if argv == ["--audit"]:
            print(json.dumps(audit()), flush=True)
            return 0
        if len(argv) == 5 and argv[0] == "--host-launch" and argv[3] == "--owner-start":
            begun = float(argv[4])
            require(
                type(APPROVED_LIMIT) is int and APPROVED_LIMIT == OUTER_LIMIT,
                "Run 6 limit has not been approved",
                Exit.CONFIGURATION,
            )
            with bootstrap_cutoff(begun + STAGES["preflight"]):
                require(
                    finite(begun) and begun <= time.monotonic(), "Invalid owner clock"
                )
                lib = frozen()
            with lib.hard_cutoff(begun + OUTER_LIMIT, Exit.WATCHDOG):
                return supervised(begun, argv[1], argv[2])
        if len(argv) == 4 and argv[0] == "--registered-child":
            begun = float(argv[3])
            require(
                type(APPROVED_LIMIT) is int and APPROVED_LIMIT == OUTER_LIMIT,
                "Run 6 limit has not been approved",
                Exit.CONFIGURATION,
            )
            with bootstrap_cutoff(begun + STAGES["preflight"]):
                require(
                    finite(begun) and begun <= time.monotonic(), "Invalid owner clock"
                )
                token = sys.stdin.buffer.readline(70).decode("ascii").strip()
            return child_entry(token, begun, argv[1], argv[2])
        return int(Exit.CONFIGURATION)
    except (Exception, KeyboardInterrupt) as error:
        print("Run 6 requires inspection: " + str(error), file=sys.stderr, flush=True)
        return int(record_error(error, Exit.CLEANUP))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
