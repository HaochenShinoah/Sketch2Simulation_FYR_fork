"""Prepare M1 run 3 and exercise its driver with an injected, guarded stand-in.

The two checks verify inputs without starting a process. Run 3 alone has a
reviewed 6,082-second bound including its emergency tail. Its live entry requires
Haochen's fresh host registration and is reserved for his own step-6 start.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import shutil
import signal
import stat

# ruff: noqa: E402 -- script and isolated tests establish the fork import path first.
import sys
import tempfile
import threading
import time
from collections import defaultdict, deque
from contextlib import contextmanager, nullcontext
from dataclasses import asdict, dataclass, replace
from enum import IntEnum
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sketch2sim.optim import basis_check, completion_exec, gate, spec_manifest
from sketch2sim.optim import specification as sp
from sketch2sim.optim import specification_exec as sx
from sketch2sim.optim.completion_run import read_block
from sketch2sim.optim.design_basis import load_design_basis
from sketch2sim.optim.hysys import (
    HysysSession,
    SessionTimeout,
    StartRefused,
    census,
)
from sketch2sim.optim.hysys.com_facts import load_registry
from sketch2sim.optim.register import load_register
from sketch2sim.optim.run_folder import new_run_id
from sketch2sim.optim.settings import loader
from sketch2sim.optim.settings.catalogue import UTILITY_RULES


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
        self.code = code
        super().__init__(message)


D0_DIR = Path("runs/m1_cs4/d0/20261128T223211Z-aa7563")
FIXTURES = Path("tests/optim/fixtures")
RESULTS = Path("tools/hysys_probes/results")
FILES = {
    "case": D0_DIR / "completed.hsc",
    "d0": D0_DIR / "d0_record.json",
    "manifest": FIXTURES / "cs4_inputs/spec_manifest.json",
    "completion": FIXTURES / "cs4/cs4_completion.json",
    "basis": FIXTURES / "cs4_inputs/design_basis.json",
    "register": FIXTURES / "cs4_inputs/modelling_register.json",
    "workbook": Path("sketch2sim/optim/settings/optim_settings.xlsx"),
    "registry": Path("sketch2sim/optim/hysys/hysys_com_facts.json"),
    "oracle11": RESULTS / "probe11_cs4_oracle.hsc",
    "oracle16": RESULTS / "probe16_cs4_oracle.hsc",
    "oracle_record": RESULTS / "probe16_cs4_oracle.json",
}
# The two HSC oracles are only hashed. D1 consumes probe 16's stored JSON.
# Source SHA-256s: run 2, P16, the F2 hand-back, and orch_state_codex.md.
# The active workbook is X4's restored version; the run-2 workbook is historical.
PINS = {
    "case": "1d0309f90da040c129aa1d8cbb02d95675ec804fce34b134bf6a3fa21f6aca20",
    "d0": "b493803617efa96e179033f28e07265d34043b216d957e93650e7ea902a39197",
    "manifest": "814c500fea14f987134d74ca192b7da24d7f2cfd01ddfc865f7556dbfea07b07",
    "completion": "06ac351393b8538b8b1cc64d71b2a474947a838ecc30fc6b999c3226824312d8",
    "basis": "2b8d5a87ea8430353b5fba3948a0001380b7b5df2aac5b1b0e2b34387d00ea4b",
    "register": "67b4ea56fbbfda9eb3839149a4e292ecb59261de201f91ee1495dbe7e9c99f9b",
    "workbook": "bf988aded11b4ce7b2dbd3b0ffa9578b5375db3c936d0ba53e4988657406864f",
    "registry": "4cc6350626734c76df1d7ac04eb15039fe8deea23ceec1b26a710fe9a8bb4479",
    "oracle11": "e53fc107678c3ff87753acf06b2b65ff5dd0d1a6f9244fba43337fb9245b2b60",
    "oracle16": "9d5ee289261abe28edbc5327f8cddb3e477fe4bc6bd982b27445c8744636d048",
    "oracle_record": "7e2160c545fc4639c91d114e0982b6bf3a0890fda8aaf3a499f9a6cc6dc4027e",
}
DEFAULT_ORACLE_COPY = (
    ROOT / "logs/codex_work/scratch/orchestrator_suite/probe16_cs4_oracle.json"
)
ORACLE_SETTING_LOCK = threading.Lock()
REGISTRY_CANONICAL_SHA256 = (
    "1b6bccc135527d4b34da77691676d27ed4b7ab784bce690d1329d2c48424204b"
)
D1_SOURCE_PINS = {
    "D1_planner_source": "96b384eeccb1edfea6d4f052f9d5a0929b53e5e2b34120f487959236783d2e86",
    "D1_executor_source": "9cfa29242508741449a7beb7950f1b6da4d25740eef6e2ec94223023a0438d8e",
}
D1_RUN3_VERSION = "m1-d1-2-run3"
FIRST_USES_SHA256 = "60cef327424300c70525769135b09767f905cecb60667e1c0881fc50f5d6b01a"
ORACLES = frozenset({"oracle11", "oracle16", "oracle_record"})
PRODUCT = ("S15", "Benzene")  # D1 gate_inputs, F2 point 5 and the cs4 manifest


def sha256(path):
    with Path(path).open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def d1_source_check():
    observed, problems = {}, {}
    for key, module in (("D1_planner_source", sp), ("D1_executor_source", sx)):
        try:
            observed[key] = sha256(module.__file__)
        except OSError as error:
            problems[key] = str(error)
        else:
            if observed[key] != D1_SOURCE_PINS[key]:
                problems[key] = "source differs from its run-3 pin"
    return observed, problems


def require_d1_sources():
    _, problems = d1_source_check()
    if problems:
        raise Refusal(Exit.INPUT, f"D1 source checks: {problems}")


def check_hashes(paths, pins):
    if set(paths) != set(FILES) or set(pins) != set(FILES):
        raise Refusal(Exit.INPUT, "the input set differs from the reviewed list")
    seen, problems = {}, {}
    for key, path in paths.items():
        try:
            seen[key] = sha256(path)
        except OSError as error:
            problems[key] = str(error)
        else:
            if seen[key] != pins[key]:
                problems[key] = f"expected {pins[key]}, found {seen[key]}"
    if problems:
        code = Exit.INTEGRITY if ORACLES.intersection(problems) else Exit.INPUT
        raise Refusal(code, f"input SHA-256 checks: {problems}")
    return seen


@dataclass
class Inputs:
    paths: dict
    hashes: dict
    plan: sp.D1Plan
    basis: object
    register: object
    d0: dict
    oracle: sp.OracleInputs
    oracle_identity: tuple
    oracle_copy: Path
    oracle_bytes: bytes


def distinct_copy(source, copy):
    """Refuse a known original name or file identity without opening it."""
    source, copy = Path(source), Path(copy)
    try:
        if source.resolve() == copy.resolve() or os.path.samestat(
            source.stat(), copy.stat()
        ):
            raise Refusal(Exit.INTEGRITY, "the proposed P16 copy is the original")
    except OSError as error:
        raise Refusal(
            Exit.INPUT, f"the P16 working copy is unavailable: {error}"
        ) from error


def read_verified_copy(source, copy, expected, opened=None):
    """Check before open and on the opened descriptor, then hash the same consumed bytes."""
    if opened is None:
        distinct_copy(source, copy)
    try:
        with Path(copy).open("rb") if opened is None else nullcontext(opened) as stream:
            if os.path.samestat(Path(source).stat(), os.fstat(stream.fileno())):
                raise Refusal(Exit.INTEGRITY, "the proposed P16 copy is the original")
            payload = stream.read()
    except OSError as error:
        raise Refusal(
            Exit.INPUT, f"the P16 working copy is unavailable: {error}"
        ) from error
    if hashlib.sha256(payload).hexdigest() != expected:
        raise Refusal(Exit.INTEGRITY, "the P16 working copy differs from its pin")
    return payload


@contextmanager
def locked_reader(source, path):
    """Windows share-read denies a writer or replacement while D1 uses its normal path."""
    if os.name != "nt":
        raise Refusal(
            Exit.CONFIGURATION, "the run-3 case and its input locks require Windows"
        )
    import _winapi
    import msvcrt

    # FILE_SHARE_READ = 1. open_osfhandle transfers ownership of this kernel handle.
    distinct_copy(source, path)
    handle = _winapi.CreateFile(
        str(path), _winapi.GENERIC_READ, 1, 0, _winapi.OPEN_EXISTING, 0, 0
    )
    try:
        descriptor = msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY)
    except BaseException:
        _winapi.CloseHandle(handle)
        raise
    with os.fdopen(descriptor, "rb") as stream:
        yield stream


@contextmanager
def d1_oracle_copy(data):
    # D1 hashes and parses the same bytes. Keep the private, identity-checked pathname
    # read-only until its normal reader finishes, including on failure.
    with (
        ORACLE_SETTING_LOCK,
        locked_reader(data.paths["oracle_record"], data.oracle_copy) as stream,
    ):
        read_verified_copy(
            data.paths["oracle_record"],
            data.oracle_copy,
            data.hashes["oracle_record"],
            stream,
        )
        previous = spec_manifest.ORACLE_RECORD_PATH
        spec_manifest.ORACLE_RECORD_PATH = data.oracle_copy
        try:
            yield
        finally:
            spec_manifest.ORACLE_RECORD_PATH = previous


def prepare(paths=None, pins=None, *, oracle_copy=None):
    """Strict readers and the P16 adapter on a verified distinct copy; no writes."""
    paths = {k: ROOT / p for k, p in FILES.items()} if paths is None else dict(paths)
    hashes = check_hashes(paths, PINS if pins is None else pins)
    require_d1_sources()
    oracle_copy = Path(oracle_copy or DEFAULT_ORACLE_COPY).absolute()
    oracle_bytes = read_verified_copy(
        paths["oracle_record"], oracle_copy, hashes["oracle_record"]
    )
    try:
        rest = spec_manifest.load_json(paths["manifest"])
        completion = spec_manifest.load_json(paths["completion"])
        block = read_block(completion)
        spec_manifest.check_completion(
            spec_manifest.parse_specification(rest),
            beds=block.beds,
            tears=block.recycles,
            energy_units=block.energy_units,
        )
        manifest = spec_manifest.assemble(rest, completion)
        basis = load_design_basis(paths["basis"])
        register = load_register(paths["register"])
        d0 = spec_manifest.load_json(paths["d0"])
        workbook = loader.read_workbook(paths["workbook"])
        utilities = {
            row.get("utility"): {
                "hysys_utility_tag": row.get("hysys_utility_tag"),
                "needs_tag": UTILITY_RULES[row.get("utility")].needs_tag,
            }
            for row in workbook.wide["tbl_utilities"]
        }
        plan = sp.plan_d1(
            manifest,
            d0,
            basis,
            product=PRODUCT,
            run3_acceptance=True,
            registry=load_registry(paths["registry"]),
            utilities=utilities,
            case_file=paths["case"],
        )
        if plan.inputs["registry_sha256"] != REGISTRY_CANONICAL_SHA256:
            raise ValueError(
                "the canonical registry used by plan_d1 differs from the reviewed digest"
            )
        uses_sha = hashlib.sha256(
            spec_manifest.canonical_json(list(sp.FIRST_EXECUTIONS_RUN3))
        ).hexdigest()
        if (
            uses_sha != FIRST_USES_SHA256
            or plan.inputs["base_key_inputs"]["d1_version"] != D1_RUN3_VERSION
        ):
            raise ValueError(
                "the effective D1 execution version or first-use declaration differs from the run-3 plan"
            )
        record = json.loads(oracle_bytes.decode("utf-8-sig"))
        oracle = sp.oracle_match_inputs(record)
        if (
            oracle.bad
            or not oracle.readings
            or set(oracle.readings) != set(oracle.tolerances)
        ):
            raise ValueError("the oracle holds missing or invalid measured tolerances")
        identity = oracle_set_identity(record)
        if d0["completed_case"]["size"] != paths["case"].stat().st_size:
            raise ValueError("the case size differs from completed_case.size")
    except (KeyError, TypeError, ValueError, OSError) as error:
        raise Refusal(Exit.INPUT, f"{type(error).__name__}: {error}") from error
    # All file readers above get paths; detect a replacement during the reads.
    check_hashes(paths, hashes)
    return Inputs(
        paths,
        hashes,
        plan,
        basis,
        register,
        d0,
        oracle,
        identity,
        oracle_copy,
        oracle_bytes,
    )


def oracle_set_identity(record):
    """The named set and reaction at the accepted P16 save."""
    saved = record["basis"]["R-101"]
    return saved["reaction_set"], saved["reaction"]


@dataclass(frozen=True)
class Bounds:
    d1: sp.D1Timeouts
    caller_s: float
    watchdog_s: float
    start_s: float = 300
    pid_s: float = 10
    quit_s: float = 90
    kill_s: float = 30
    margin_s: float = 200

    native_query_s: float = 60
    poll_s: float = 2
    visible_s: float = 30
    input_io_s: float = 35
    evidence_s: float = 50
    shutdown_io_s: float = 6
    final_io_s: float = 35
    emergency_io_s: float = 10
    monitor_sql_s: float = 30
    monitor_windows_s: float = 5

    @property
    def census_s(self):
        return 2 * self.native_query_s

    @property
    def preflight_s(self):
        return self.census_s + self.input_io_s

    @property
    def startup_wall_s(self):
        return (
            self.census_s
            + self.start_s
            + self.pid_s
            + self.poll_s
            + self.census_s
            + self.visible_s
        )

    @property
    def shutdown_wall_s(self):
        quit_path = max(2 * self.kill_s, 2 * self.quit_s + self.kill_s)
        stopped = (
            quit_path
            + 2 * (self.census_s + self.poll_s)
            + 2 * self.native_query_s
            + self.shutdown_io_s
        )
        # Stop new samples before Quit. A single in-flight sample drains concurrently.
        monitor = (
            self.census_s
            + self.monitor_sql_s
            + self.monitor_windows_s
            + self.shutdown_io_s
        )
        return max(stopped, monitor)

    @property
    def final_wall_s(self):
        return self.census_s + self.final_io_s

    @property
    def emergency_s(self):
        # Identity check plus taskkill, then a separate final two-query census.
        return 2 * self.native_query_s + self.census_s + self.emergency_io_s

    def floor(self, recycles):
        values = vars(self)
        if any(
            type(x) not in (int, float) or not math.isfinite(x) or x <= 0
            for k, x in values.items()
            if k != "d1"
        ):
            raise Refusal(
                Exit.CONFIGURATION, "all watchdog bounds must be finite and positive"
            )
        return (
            self.preflight_s
            + self.startup_wall_s
            + 4 * self.caller_s
            + self.d1.total(recycles=recycles)
            + self.evidence_s
            + self.shutdown_wall_s
            + self.final_wall_s
        )

    def check(self, recycles):
        minimum = self.floor(recycles) + self.margin_s
        if self.watchdog_s < minimum:
            raise Refusal(
                Exit.CONFIGURATION, f"watchdog {self.watchdog_s} s is below {minimum} s"
            )
        return minimum

    def check_live(self, recycles):
        self.check(recycles)
        encoded = json.dumps(asdict(self), sort_keys=True, separators=(",", ":"))
        if (
            hashlib.sha256(encoded.encode("ascii")).hexdigest() != RUN3_BOUNDS_SHA256
            or recycles != 2
            or self.floor(recycles) != 5632
            or self.watchdog_s + self.emergency_s != 6082
        ):
            raise Refusal(
                Exit.CONFIGURATION,
                "Run 3 requires the reviewed deadlines and the inclusive 6,082 s limit",
            )


# The canonical named deadlines below are independently pinned to the approved
# worksheet. Moving seconds between two stages must also require a new review.
RUN3_BOUNDS_SHA256 = "cd4dce299f511363fb012836a6a468731ae15debf062d39444b606eaa439d190"
PROPOSED = Bounds(
    sp.D1Timeouts(
        read_s=120,
        tags_s=120,
        segments_s=330,
        reaction_set_s=120,
        writes_s=120,
        release_s=330,
        column_s=330,
        final_specs_s=330,
        recycle_settings_s=120,
        gate_s=120,
        save_s=120,
        save_wait_s=30,
        snapshot_s=120,
    ),
    caller_s=120,
    watchdog_s=5832,
)


# Expected coverage in run 2's pinned record. The typed terms and C3.1 supply the rules.
INVARIANTS = {
    "representation:V-101:add_outlets": {
        "V-101:VapourProduct:attached",
        "V-101:VapourProduct:no_flow",
    },
    "representation:R-101:two_beds": {
        "R-101:bed_1:connections",
        "R-101:quench_mixer:connections",
        "R-101:bed_2:connections",
        "R-101:bed_1:energy_stream",
        "R-101:bed_1:adiabatic",
        "R-101:bed_2:energy_stream",
        "R-101:bed_2:adiabatic",
        "R-101:quench_mixer:balance",
    },
}
KINETICS = "uncertain_physics:HDA:kinetics"


def recheck(session, data, log):
    reading = completion_exec.read_case(session, log=log)
    table = data.d0["handle_table"]
    specs = {
        uid: completion_exec.read_column_specs(session, unit["hysys_name"])
        for uid, unit in table["units"].items()
        if "specs" in unit
    }
    log("reopen.column_specs", specs)
    problems = completion_exec.recheck_handle_table(table, reading, specs=specs)
    for name in data.plan.recycles:
        value = session.case.Flowsheet.Operations.Item(name).IsIgnored
        log("reopen.recycle", {"name": name, "IsIgnored": value})
        if not sp.same_value(value, True):
            problems.append(
                f"{name}.IsIgnored was {value!r} after reopening the work copy"
            )
    if problems:
        raise Refusal(Exit.PROTOCOL, f"completed-case handle recheck: {problems}")


def validation(session, data, log):
    """Read the solved case, then check that C3.1 covered each required item."""
    operations = completion_exec.structure_operations(
        completion_exec.read_case(session, log=log)
    )
    args = sp.validator_arguments(
        data.plan,
        lookup=sx.case_lookup(session, data.plan, log=log),
        operations=operations,
    )
    # Reuse the observations given to C3.1 to expose each term's individual status.
    fresh, cache = args["reader"], {}

    def read(handle):
        key = handle.model_dump_json()
        if key not in cache:
            cache[key] = fresh(handle)
        return cache[key]

    args["reader"] = read
    args["inputs"] = [
        basis_check.InputRecord(path=str(data.paths[k]), sha256=data.hashes[k])
        for k in ("case", "d0", "basis", "register", "manifest", "completion")
    ]
    report = basis_check.validate(data.basis, data.register, **args).as_json()
    terms = {}
    missing, failed = [], []
    for entry_id, expected in INVARIANTS.items():
        entry = data.register.get(entry_id)
        raw_terms = basis_check.resolve_terms(data.d0, entry.invariant.key)
        found = {}
        for term in basis_check.parse_terms(raw_terms):
            answer = basis_check.check_term(term, read, operations)
            found[term.id] = {"status": answer.status, "detail": answer.found}
        terms[entry_id] = found
        items = report["checks"].get(entry_id, [])
        if not items or any(n["entry"] == entry_id for n in report["not_checked"]):
            missing.append(entry_id)
        for key in sorted(expected):
            status = found.get(key, {}).get("status")
            if status == "failed":
                failed.append(key)
            elif status != "passed":
                missing.append(key)

    # The bed duty/energy terms above complement the mixer's actual energy connections.
    energy = operations.get("R-101 Quench Mixer", {}).get("energy")
    if energy is None:
        missing.append("R-101 Quench Mixer attached energy streams")
    elif energy:
        failed.append("R-101 Quench Mixer has an energy stream")
    quench_consumers = [
        name
        for name, operation in operations.items()
        if "Quench Gas" in operation["feeds"]
    ]
    if quench_consumers != ["R-101 Quench Mixer"]:
        failed.append("Quench Gas must enter only the interbed mixer")
    supplemental = [
        {
            "entry": "representation:R-101:two_beds",
            "trigger": "invariant_failed",
            "found": problem,
        }
        for problem in failed
        if problem == "R-101 Quench Mixer has an energy stream"
        or problem == "Quench Gas must enter only the interbed mixer"
    ]
    decision = data.register.get(KINETICS).decision
    kinetics = data.basis.reaction("HDA").kinetics
    accepted = (
        decision is not None
        and decision.covers("basis_unknown", kinetics.nominal_set.id, ["fitted_range"])
        and any(
            item["trigger"] == "basis_unknown" and item["status"] == "accepted"
            for item in report["checks"].get(KINETICS, ())
        )
    )
    if not accepted:
        missing.append("the recorded basis_unknown acceptance for turton_problem_13_11")
    fractions = args["void_fractions"].get("R-101", {})
    if (
        set(fractions) != {bed.hysys_name for bed in data.plan.beds}
        or kinetics.rate_basis == "unknown"
    ):
        missing.append("both bed void fractions and a known rate basis")
    else:
        failed.extend(
            basis_check.rate_basis_mismatches(kinetics, args["void_fractions"])
        )
    topology = "representation:R-101:two_beds"
    for finding in supplemental:
        entry = {
            "trigger": finding["trigger"],
            "status": "stop",
            "found": finding["found"],
            "question": basis_check.question_id(topology),
        }
        report["checks"][topology] = [
            item for item in report["checks"][topology] if item["status"] != "passed"
        ]
        report["checks"][topology].append(entry)
    # Keep the public C3.1 report independently usable, including the two
    # additional checks on the fresh mixer. Record the positive determinations too.
    if not supplemental and energy is not None:
        report["checks"][topology].append(
            {
                "trigger": None,
                "status": "passed",
                "found": "The quench mixer has no attached energy stream and is the only Quench Gas consumer.",
            }
        )
    for why in missing:
        if why not in {v["reason"] for v in report["not_checked"]}:
            report["not_checked"].append(
                {"entry": None, "what": "run-3 required check", "reason": why}
            )
    if failed:
        report["verdict"] = "stop"
    elif missing and report["verdict"] == "pass":
        report["verdict"] = "unknown"
    if report["verdict"] == "stop":
        failed.append("C3.1 stop")
    elif report["verdict"] != "pass":
        missing.append("C3.1 verdict " + report["verdict"])
    return basis_check.Report.model_validate_json(json.dumps(report)).as_json(), {
        "terms": terms,
        "mixer_energy_streams": energy,
        "quench_consumers": quench_consumers,
        "supplemental_findings": supplemental,
        "basis_unknown_accepted": accepted,
        "rate_basis": kinetics.rate_basis,
        "bed_void_fractions": fractions,
        "failed": failed,
        "missing": missing,
    }


def finite_number(value):
    return (
        type(value) in (float, int)
        and math.isfinite(value)
        and not gate.is_sentinel(value)
    )


def recorded_law(data, d1_record):
    """Require X8's fresh first-release case/set/reaction observation as one group."""
    item = d1_record.get("observed_law")
    held = d1_record.get("law_read_back") or {}
    diagnostics = {
        "during_basis_change": held,
        "after_end_held": d1_record.get("law_after_end"),
        "active_reactions_during_build": held.get("ActiveReactions"),
        "oracle_active_reaction": data.oracle_identity[1],
    }
    expected = dict(
        data.oracle.law,
        reaction=data.oracle_identity[1],
        active_reactions=[data.oracle_identity[1]],
        reaction_set=data.oracle_identity[0],
    )
    expected.update(
        {f"set of {bed.hysys_name}": data.oracle_identity[0] for bed in data.plan.beds}
    )
    missing = {"rows": {}, "missing": list(expected), "failed": []}
    if not isinstance(item, dict):
        return missing, diagnostics
    bed_names = {b.hysys_name for b in data.plan.beds}
    base_path = Path(d1_record["base_case"]["path"])
    expected_path = base_path.parents[2] / "run3" / "completed.hsc"
    release = d1_record["solves"][0]
    keys = {
        "run_id": d1_record["run_id"],
        "d0_run_id": data.d0["run_id"],
        "manifest_sha256": data.plan.manifest_sha256,
        "completed_case_sha256": data.hashes["case"],
        "read_point": "after_first_release_quiescence",
    }
    law = item.get("law")
    members = item.get("active_reactions")
    if (
        any(item.get(key) != value for key, value in keys.items())
        or not isinstance(item.get("case_path"), str)
        or Path(item["case_path"]) != expected_path
        or release.get("kind") != "release"
        or release.get("label") != "open loop"
        or release.get("outcome") != "ok"
        or release.get("block") != "release"
        or type(release.get("polls")) is not int
        or release["polls"] < 2
        or not finite_number(release.get("wait_s"))
        or release["wait_s"] < 0
        or not finite_number(item.get("heat_of_reaction_value"))
        or not isinstance(law, dict)
        or not isinstance(item.get("bed_sets"), dict)
        or set(item["bed_sets"]) != bed_names
        or item.get("reaction_set") != data.plan.set_name
        or not isinstance(item.get("reaction"), str)
        or not item["reaction"]
        or members != [item["reaction"]]
        or item["reaction"] != data.plan.law.reaction
        or any(name != item["reaction_set"] for name in item["bed_sets"].values())
    ):
        diagnostics["observation_problem"] = (
            "the first-release observation does not identify the active case, set, reaction and both beds"
        )
        return missing, diagnostics
    actual = {
        **law,
        "reaction": item["reaction"],
        "active_reactions": members,
        "reaction_set": item["reaction_set"],
    }
    actual.update({f"set of {name}": item["bed_sets"][name] for name in bed_names})
    report = {"rows": {}, "missing": [], "failed": []}
    for key, wanted in expected.items():
        value = actual.get(key)
        if isinstance(wanted, (list, tuple)):
            complete = isinstance(value, (list, tuple)) and len(value) == len(wanted)
            if complete:
                complete = all(
                    bool(v) and isinstance(v, str)
                    if isinstance(w, str)
                    else finite_number(v)
                    for v, w in zip(value, wanted, strict=True)
                )
        elif key in ("basis_code", "phase"):
            complete = sp.same_law_value(key, value, value)
        elif isinstance(wanted, str):
            complete = isinstance(value, str) and bool(value)
        else:
            complete = finite_number(value)
        source = (
            f"bed_sets.{key[7:]}"
            if key.startswith("set of ")
            else key
            if key in ("reaction", "active_reactions", "reaction_set")
            else "law." + key
        )
        report["rows"][key] = {
            "observed": value,
            "oracle": wanted,
            "source": "d1_record.observed_law." + source,
            "timing": item["read_point"],
        }
        if not complete:
            report["missing"].append(key)
        elif not sp.same_law_value(key, value, wanted):
            report["failed"].append(key)
    return report, diagnostics


def reactor_evidence(data, record, snapshot):
    """Distinguish failed predictions with both bed observations from unreadable inputs."""

    def malformed(detail):
        raise Refusal(
            Exit.INCOMPLETE, "incomplete or inconsistent reactor check: " + detail
        )

    if not isinstance(record, dict) or type(record.get("passed")) is not bool:
        malformed("aggregate passed must be a Boolean")
    if (
        record.get("band") != dict(sp.REACTOR_CHECK_BAND._asdict())
        or record.get("basis") != data.plan.law.basis
    ):
        malformed("band or rate basis differs from the reviewed reactor check")
    beds = record.get("beds")
    if not isinstance(beds, list) or len(beds) != len(data.plan.beds):
        malformed("both bed rows are required")
    missing, failed = [], []
    for row, bed in zip(beds, data.plan.beds, strict=True):
        if (
            not isinstance(row, dict)
            or (row.get("bed"), row.get("inlet"), row.get("outlet"))
            != (bed.hysys_name, bed.inlet, bed.outlet)
            or type(row.get("within")) is not bool
        ):
            malformed("bed identity, sequence or within status")
        fields = (
            "module_T_C",
            "read_T_C",
            "module_conversion",
            "read_conversion",
            "dT_K",
            "d_conversion",
        )
        if data.plan.law.basis == "concentration":
            fields += ("Zbar",)
        if "error" in row or not all(finite_number(row.get(f)) for f in fields):
            missing.append(
                f"reactor check {bed.hysys_name}: "
                + str(row.get("error", "missing finite bed observation"))
            )
            continue
        streams = snapshot.get("streams")
        snapshot_beds = snapshot.get("beds")
        if not isinstance(streams, dict) or not isinstance(snapshot_beds, dict):
            malformed("the paired snapshot streams or beds are missing")
        inlet, outlet = streams.get(bed.inlet), streams.get(bed.outlet)
        saved_bed = snapshot_beds.get(bed.hysys_name)
        if not all(isinstance(x, dict) for x in (inlet, outlet, saved_bed)):
            malformed("the snapshot is missing a named inlet, outlet or bed")
        inlet_flows, outlet_flows = (
            inlet.get("flows_kgmole_h"),
            outlet.get("flows_kgmole_h"),
        )
        if not isinstance(inlet_flows, dict) or not isinstance(outlet_flows, dict):
            malformed("paired component flows are missing in the snapshot")
        component = data.plan.law.base_component
        feed, product = inlet_flows.get(component), outlet_flows.get(component)
        temperature = outlet.get("T_C")
        if (
            not all(finite_number(x) for x in (feed, product, temperature))
            or feed <= 0
            or saved_bed.get("outlet") != bed.outlet
            or saved_bed.get("outlet_T_C") != temperature
            or row["read_T_C"] != temperature
            or row["read_conversion"] != 1.0 - product / feed
        ):
            malformed(
                f"{bed.hysys_name}: outlet temperature or base-component conversion does not agree with the paired solved snapshot"
            )
        dt = row["module_T_C"] - row["read_T_C"]
        dx = row["module_conversion"] - row["read_conversion"]
        within = (
            abs(dt) <= record["band"]["kelvin"]
            and abs(dx) <= record["band"]["conversion"]
        )
        if (
            dt != row["dT_K"]
            or dx != row["d_conversion"]
            or row["within"] is not within
        ):
            malformed(
                "reported per-bed result contradicts the two numerical comparisons"
            )
        if not within:
            failed.append("reactor check " + bed.hysys_name)
    if record["passed"] is not all(row["within"] is True for row in beds):
        malformed("aggregate passed contradicts the per-bed results")
    return missing, failed


def recorded_base_size(record, directory):
    base = record.get("base_case") if isinstance(record, dict) else None
    if (
        not isinstance(base, dict)
        or record.get("run_id") != directory.name
        or base.get("path") != str(directory / sp.BASE_CASE_FILE)
        or type(base.get("size")) is not int
        or base["size"] <= 0
    ):
        raise ValueError("invalid saved base identity or size")
    return base["size"]


def checked_record(
    data, record, gated, gate_record, directory, bounds, journal, returned, match
):
    """Validate persisted D1 provenance and the shapes needed by its downstream readers."""

    def invalid(why):
        raise Refusal(
            Exit.INCOMPLETE, "the saved D1 record is incomplete or inconsistent: " + why
        )

    if not isinstance(record, dict):
        invalid("expected a JSON object")
    expected = {
        "run_id": directory.name,
        "run_name": data.plan.d0.run_name,
        "d0_run_id": data.d0["run_id"],
        "d1_version": data.plan.inputs["base_key_inputs"]["d1_version"],
        "inputs": sp._thaw(data.plan.inputs),
        "timeouts": bounds.d1.record(),
        "deadline_total_s": data.plan.deadline_total(bounds.d1),
        "law": data.plan.law.as_json(),
        "since_verified": list(data.plan.since_verified),
    }
    for key, value in expected.items():
        if record.get(key) != value:
            invalid(key)
    # JSON booleans are observations. Python mapping equality equates True with 1.
    persisted_gate = {k: gate_record[k] for k in ("status", "failure_label", "hidden")}
    if spec_manifest.canonical_json(record.get("gate")) != spec_manifest.canonical_json(
        persisted_gate
    ):
        invalid("the D1 gate does not contain the same typed observations")
    uses = record.get("uses")
    if (
        not isinstance(uses, list)
        or not all(isinstance(u, str) for u in uses)
        or not uses
        or uses != sorted(set(uses))
    ):
        invalid("invalid list of used COM members")
    used = set(uses)
    if (
        used - {r.use for r in sp.MEMBERS}
        or journal.d1_uses != used
        or record.get("first_executions_used")
        != [u for u in sp.FIRST_EXECUTIONS_RUN3 if u in used]
    ):
        invalid(
            "the recorded COM uses disagree with the declaration or observed D1 call log"
        )
    if isinstance(record.get("observed_law"), dict):
        fresh = {r.use for r in sp.MEMBERS if r.use.endswith("@first_release")}
        if not fresh.issubset(used) or not fresh.issubset(journal.d1_uses):
            invalid("an observed law was claimed without all first-release COM uses")
    outcome = record.get("outcome")
    expected_status = gate_record["status"]
    if (
        expected_status == "ok"
        and record.get("observed_law") is None
        and isinstance(match, dict)
        and match.get("verdict") == "incomplete"
    ):
        expected_status = "failed"
    if not isinstance(outcome, dict) or outcome.get("status") != expected_status:
        invalid("outcome contradicts the gate status")
    if not isinstance(returned, sx.D1Result) or (
        returned.status != outcome["status"]
        or returned.stopped_at != outcome.get("stopped_at")
        or returned.failure_label != gate_record["failure_label"]
        or returned.gate_record != directory / sp.GATE_RECORD_FILE
        or returned.d1_record != directory / sp.D1_RECORD_FILE
        or returned.match_report != directory / sp.MATCH_REPORT_FILE
        or not isinstance(match, dict)
        or returned.verdict != match.get("verdict")
        or returned.base_case
        != (
            None if gate_record["status"] == "failed" else directory / sp.BASE_CASE_FILE
        )
    ):
        invalid(
            "the returned D1 result disagrees with the durable outcome, label or artifacts"
        )
    checked_gate_observations(gate_record, data.plan, journal)
    if gate_record["status"] == "failed":
        if (
            match.get("reason") != f"stage 1: {returned.failure_label}"
            or record.get("base_case") is not None
            or record.get("reactor_check") is not None
            or outcome.get("error") is not None
        ):
            invalid(
                "a failed gate contradicts the recorded base, reactor check or error"
            )
        return
    if outcome != {
        "status": expected_status,
        "stopped_at": None,
        "stop_reason": None,
        "error": None,
    }:
        invalid("outcome contradicts a completed run")
    if gated.manifest_sha256 != data.plan.manifest_sha256:
        invalid("the gated manifest differs from the incoming assembled manifest")
    if (
        recorded_base_size(record, directory)
        != (directory / sp.BASE_CASE_FILE).stat().st_size
    ):
        invalid("saved base identity or size")
    for key in ("blocks", "solves", "tags"):
        rows = record.get(key)
        if (
            not isinstance(rows, list)
            or not rows
            or not all(isinstance(row, dict) for row in rows)
        ):
            invalid(key)
    if any(
        row.get("outcome") != "ok"
        for key in ("blocks", "solves")
        for row in record[key]
    ):
        invalid("a failed block or solve accompanies a successful D1 outcome")
    objects = record.get("objects")
    if not isinstance(objects, dict) or not all(
        b.hysys_name in objects for b in data.plan.beds
    ):
        invalid("objects")
    for row in objects.values():
        if (
            not isinstance(row, dict)
            or not isinstance(row.get("reads"), dict)
            or not isinstance(row.get("writes"), list)
            or not all(isinstance(w, dict) for w in row["writes"])
        ):
            invalid("object reads and writes")
    for key in ("law_read_back", "law_after_end"):
        if not isinstance(record.get(key), dict):
            invalid(key)


def checked_match(data, d1_record, match):
    """Reproduce the stored comparison using its snapshot and the pinned oracle."""
    oracle_hash = data.hashes["oracle_record"]
    path = data.oracle_copy
    for item in (d1_record.get("oracle_record"), match.get("oracle_record_read")):
        if (
            not isinstance(item, dict)
            or not isinstance(item.get("path"), str)
            or item.get("sha256") != oracle_hash
            or Path(item.get("path", "")).resolve() != path
        ):
            raise Refusal(
                Exit.INCOMPLETE, "the D1 outputs do not identify the pinned oracle"
            )
    if (
        not isinstance(match.get("oracle_record"), str)
        or Path(match["oracle_record"]) != path
        or match.get("oracle_keys_unmapped") != list(data.oracle.unmapped)
        or match.get("oracle_readings_bad") != list(data.oracle.bad)
    ):
        raise Refusal(
            Exit.INCOMPLETE,
            "the match does not identify its oracle copy or mapping diagnostics",
        )
    if not isinstance(match.get("snapshot"), dict) or not isinstance(
        d1_record.get("reactor_check"), dict
    ):
        raise Refusal(
            Exit.INCOMPLETE, "the snapshot or reactor-check observations are missing"
        )
    reactor_missing, reactor_failed = reactor_evidence(
        data, d1_record["reactor_check"], match["snapshot"]
    )
    if match.get("reactor_check") != d1_record["reactor_check"]:
        raise Refusal(
            Exit.INCOMPLETE,
            "the reactor evidence differs between the match and D1 records",
        )
    observed, diagnostic = recorded_law(data, d1_record)
    law = {
        k: v["observed"] for k, v in observed["rows"].items() if k in data.oracle.law
    }
    repeated = sp.match_report(
        match["snapshot"],
        oracle=data.oracle.readings,
        tolerances=data.oracle.tolerances,
        record_exists=True,
        reactor=d1_record["reactor_check"],
        law=law or None,
        oracle_law=data.oracle.law,
    )
    comparable = ["readings", "waits", "statistic", "not_compared", "record_exists"]
    if not observed["missing"]:
        comparable.extend(("reaction_set", "verdict", "failed"))
    if any(match.get(k) != repeated[k] for k in comparable):
        raise Refusal(
            Exit.INCOMPLETE,
            "the stored D1 rows or verdict differ from the pinned comparison",
        )
    rows = repeated["readings"]
    if set(data.oracle.readings) - {row["reading"] for row in rows}:
        raise Refusal(
            Exit.INCOMPLETE, "the snapshot comparison omitted a required oracle reading"
        )
    missing = [
        row["reading"]
        for row in rows
        if row["result"] not in ("within", "failed: outside")
    ]
    failed = [row["reading"] for row in rows if row["result"] == "failed: outside"]
    missing.extend(reactor_missing)
    failed.extend(reactor_failed)
    return {
        "reading_count": len(rows),
        "missing": missing,
        "failed": failed,
        "observed_law": observed,
        "D1_held_diagnostics": diagnostic,
    }


def diagnostic_json(item):
    """Encode non-finite COM diagnostics without altering what D1 or the gate receives."""
    if isinstance(item, dict):
        return {key: diagnostic_json(value) for key, value in item.items()}
    if isinstance(item, (list, tuple)):
        return [diagnostic_json(value) for value in item]
    if isinstance(item, float) and not math.isfinite(item):
        return {"nonfinite": str(item)}
    return item


def dump_new(path, value):
    with Path(path).open("x", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=False, allow_nan=False, indent=2)
        stream.write("\n")


def write_summary(log_dir, payload, *, emergency=False):
    # An emergency can supersede a provisional normal summary. A normal writer
    # can never replace an emergency publication, even when already in filesystem I/O.
    target = log_dir / "summary.json"
    temporary = log_dir / f".summary.{threading.get_ident()}.tmp"
    dump_new(temporary, payload)
    if emergency:
        temporary.replace(target)
    else:
        try:
            temporary.rename(
                target
            )  # atomic no-replace on Windows, the only supported host
        except FileExistsError:
            temporary.unlink()


@contextmanager
def wall_stage(
    name,
    seconds,
    expire,
    *,
    factory=threading.Timer,
    stop_before_dispatch=False,
    absolute_cutoff=None,
):
    """The absolute monotonic cutoff still applies if the timer callback is delayed."""
    cutoff = time.monotonic() + seconds if absolute_cutoff is None else absolute_cutoff
    lock = threading.Lock()
    alarm_done = threading.Event()
    state = "armed"

    def alarm():
        nonlocal state
        with lock:
            if state != "armed":
                return
            state = "expired"
        try:
            expire(name)
        finally:
            alarm_done.set()

    if seconds <= 0:
        alarm()
        raise Refusal(Exit.WATCHDOG, f"the {name} budget was exhausted")
    timer = factory(seconds, alarm)
    timer.daemon = True
    timer.start()
    try:
        if time.monotonic() >= cutoff:
            alarm()
        if state == "expired":
            raise Refusal(Exit.WATCHDOG, f"the {name} alarm fired before this step")
        yield
    finally:
        with lock:
            if state == "armed" and time.monotonic() < cutoff:
                state = "finished"
            expired = state != "finished"
        if expired:
            alarm()
            alarm_done.wait()
        timer.cancel()
        if expired and stop_before_dispatch:
            raise Refusal(Exit.WATCHDOG, f"the {name} budget expired before dispatch")


class Journal:
    def __init__(self, directory):
        self.stream = (directory / "run3.jsonl").open("x", encoding="utf-8")
        self.lock = threading.Lock()
        self.step = "inputs"
        self.started = time.monotonic()
        self.deadlines = []
        self.d1_uses = set()
        self.gate_inputs = None
        self.gate_reads = []
        self.last_native_failure_gate = None
        self.expired = threading.Event()

    def log(self, event, record):
        with self.lock:
            if event == "d1" and self.step.startswith("d1") and record.get("block"):
                self.step = "d1." + record["block"]
                if record["block"] == "gate":
                    self.gate_reads.append(record)
                # _Run logs failures from inside its exception handler. Keep the canonical
                # classification without retaining a native object or its traceback.
                if "error" in record and self.gate_inputs is not None:
                    error = sys.exception()
                    if gate.is_com_error(error) or gate.is_timeout(error):
                        outcome = gate.SolveOutcome(error=error, step=record["step"])
                        self.last_native_failure_gate = gate.gate_record(
                            gate.classify(outcome, None, self.gate_inputs), None
                        )
                use = record.get("use")
                if isinstance(use, str):
                    self.d1_uses.add(use)
                    # D1's hold/release call records the last member of this one composite:
                    # accessing this case's Solver is followed by assigning CanSolve.
                    if use == "solver.CanSolve.put":
                        self.d1_uses.add("simulation_case.Solver.get")
            if event == "timeout":
                self.deadlines.append({"step": self.step, **record})
            row = {
                "t_s": round(time.monotonic() - self.started, 6),
                "step": self.step,
                "event": event,
                "record": record,
            }
            self.stream.write(
                json.dumps(diagnostic_json(row), allow_nan=False, default=str) + "\n"
            )
            self.stream.flush()

    @contextmanager
    def block(self, name):
        if self.expired.is_set() and name not in ("close", "quit"):
            raise Refusal(Exit.WATCHDOG, "the watchdog expired before this step")
        self.step = name
        self.log("enter", {})
        try:
            yield
        except BaseException as error:
            self.log("end", {"outcome": type(error).__name__, "detail": str(error)})
            raise
        else:
            self.log("end", {"outcome": "returned"})


class ProcessMonitor:
    """The run-2 monitor measurements on the owned PID, on a thread with no COM."""

    def __init__(self, sampler, session, journal, interval=5):
        self.sampler, self.session, self.journal = sampler, session, journal
        self.interval = interval
        self.stop_event = threading.Event()
        self.thread = threading.Thread(target=self.work, daemon=True)
        self.samples, self.baseline, self.sql = [], None, []
        self.refresh, self.previous = True, None
        self.begun = time.monotonic()
        self.identity = (session.own_pid, session.own_started)

    def sample(self):
        pid, started = self.identity
        now = census(self.session.processes)
        if pid not in now.running or now.started.get(pid) != started:
            return
        stamp, label = time.monotonic(), self.journal.step
        if self.previous != label:
            self.previous, self.begun = label, stamp
            self.refresh = True
        sql_errors = {}
        if self.refresh:
            try:
                listed = self.sampler.pids_named("sqlservr.exe")
                if isinstance(listed, list):
                    self.sql = sorted(set(listed))
                else:
                    sql_errors["listing"] = str(listed)
            except OSError as error:
                sql_errors["listing"] = str(error)
            self.refresh = False
        known = None if self.baseline is None else {w["hwnd"] for w in self.baseline}
        row = {
            "t": stamp - self.journal.started,
            "age_s": stamp - self.begun,
            "label": label,
            "pid": pid,
            "cpu_s": None,
            "exited": None,
            "working_set_mb": None,
            "windows": None,
            "aspen_errors": {},
            "sqlservr_cpu_s": {},
            "sqlservr_errors": sql_errors,
        }
        try:
            row["cpu_s"], row["exited"] = self.sampler.times(pid)
        except OSError as error:
            row["aspen_errors"]["cpu_time_and_exit"] = str(error)
        for key, read in (
            ("working_set_mb", lambda: self.sampler.working_set_mb(pid)),
            ("windows", lambda: self.sampler.windows(pid, known)),
        ):
            try:
                row[key] = read()
            except OSError as error:
                row["aspen_errors"][key] = str(error)
        for ancillary_pid in self.sql:
            try:
                row["sqlservr_cpu_s"][ancillary_pid] = self.sampler.cpu_s(ancillary_pid)
            except OSError as error:
                sql_errors[ancillary_pid] = str(error)
        self.samples.append(row)
        self.journal.log("monitor", row)

    def work(self):
        while not self.stop_event.wait(self.interval):
            try:
                self.sample()
            except Exception as error:
                self.journal.log("monitor.error", {"detail": str(error)})

    def start(self):
        self.thread.start()

    def after_open(self):
        try:
            self.baseline = self.sampler.windows(self.identity[0], None)
        except OSError as error:
            self.journal.log("monitor.baseline", {"windows": None, "error": str(error)})
        else:
            self.journal.log("monitor.baseline", {"windows": self.baseline})

    def classify(self, step, seconds=None):
        # Reuse the frozen driver's pure probe-15 classification. No run-2 entry point is called.
        from tools.hysys_probes.hysys_cs4_run2_d0 import classify

        return classify(list(self.samples), self.baseline, step, seconds)

    def stop(self):
        self.stop_event.set()
        # A native census can take two successive 60 s calls. The shutdown-stage
        # alarm remains armed until this in-flight sample and all its journal I/O end.
        self.thread.join()


def census_record(table):
    value = census(table)
    return {
        "running": sorted(value.running),
        "ended": sorted(value.ended),
        "unreadable": sorted(value.unreadable),
        "error": value.error,
        "may_start": value.may_start,
    }


def integrity(data):
    observed, problems = {}, {}
    for name, path in data.paths.items():
        try:
            observed[name] = sha256(path)
            if observed[name] != data.hashes[name]:
                problems[name] = "changed"
        except OSError as error:
            problems[name] = str(error)
    try:
        read_verified_copy(
            data.paths["oracle_record"], data.oracle_copy, data.hashes["oracle_record"]
        )
    except Refusal as error:
        problems["oracle_working_copy"] = str(error)
    source_hashes, source_problems = d1_source_check()
    problems.update(source_problems)
    return {"sha256": observed, "d1_source_sha256": source_hashes, "problems": problems}


def classify_evidence(match, coverage):
    law = match["observed_law"]
    missing = match["missing"] + law["missing"] + coverage["missing"]
    failed = match["failed"] + law["failed"] + coverage["failed"]
    if missing:
        return Exit.INCOMPLETE, {
            "missing": missing,
            "failed": failed,
            "complete": False,
        }
    code = Exit.MISMATCH if failed else Exit.ACCEPTED
    return code, {"missing": [], "failed": failed, "complete": True}


def stage1_hidden(hidden, inputs):
    """Check the serialized field types of the stage-1 producer, including partial reads."""
    if not isinstance(hidden, dict) or set(hidden) != set(gate.HIDDEN_KEYS):
        return False
    if type(hidden["timeout"]) is not bool or any(
        hidden[key] is not None and type(hidden[key]) is not bool
        for key in ("solver_idle", "over_specified", "purity_spec_met")
    ):
        return False
    columns = {column.name for column in inputs.columns}
    recycles = {recycle.name for recycle in inputs.recycles}
    for name, names, kind in (
        ("columns", columns, bool),
        ("degrees_of_freedom", columns, int),
        ("recycles", recycles, str),
    ):
        fields = hidden[name]
        if (
            not isinstance(fields, dict)
            or set(fields) != names
            or any(
                value is not None and type(value) is not kind
                for value in fields.values()
            )
        ):
            return False
    unknown, count = hidden["unknown"], hidden["sentinels"]
    if unknown is None:
        if count is not None:
            return False
    elif (
        not isinstance(unknown, list)
        or type(count) is not int
        or count != len(unknown)
        or any(
            not isinstance(item, dict)
            or set(item) != {"object", "name", "member"}
            or not all(isinstance(v, str) for v in item.values())
            for item in unknown
        )
    ):
        return False
    if any(
        hidden[k] is not None and not finite_number(hidden[k])
        for k in ("balance_rel_error", "product_flow_kgmole_h")
    ):
        return False
    error = hidden["com_error"]
    return error is None or (
        isinstance(error, dict)
        and set(error) == {"hresult", "scode", "message", "step"}
        and type(error["hresult"]) is int
        and (error["scode"] is None or type(error["scode"]) is int)
        and isinstance(error["message"], str)
        and error["step"] in gate.STEPS
    )


class GateReadback:
    """Serve the gate's own journaled reads, in order, without a live object."""

    def __init__(self, returned, name, prefix):
        self.returned, self.name, self.prefix = returned, name, prefix

    def take(self, use, unit=None):
        values = self.returned.get((self.name, use, unit))
        if not values:
            raise ValueError(f"missing gate read {self.name!r} {use} {unit!r}")
        return values.popleft()

    def __getattr__(self, member):
        path = f"{self.prefix}.{member}"
        if (self.name, path + ".get", None) in self.returned:
            return self.take(path + ".get")
        # A RealVariable logs its IsKnown and GetValue rather than the object itself.
        return GateReadback(self.returned, self.name, path)

    def GetValue(self, unit):
        return self.take(self.prefix + ".GetValue.call", unit)


def numeric_gate_read(value):
    # D1 logs nonfinite native floats as these exact spellings. Let the canonical
    # gate handle them as unknown, including an element within a component vector.
    if isinstance(value, str) and value in ("nan", "inf", "-inf"):
        return float(value)
    if isinstance(value, list):
        return [numeric_gate_read(item) for item in value]
    return value


def checked_gate_observations(record, plan, journal):
    """Apply the production stage-1 classifier to the recorded observations."""
    if not journal.gate_reads or "error" in journal.gate_reads[-1]:
        # A COM failure before or during the gate supplies no complete snapshot.
        # The observation was classified while its real exception was available.
        observed = journal.last_native_failure_gate
    else:
        returned = defaultdict(deque)
        for row in journal.gate_reads:
            if "result" in row:
                key = (row.get("name"), row["use"], row.get("unit"))
                returned[key].append(numeric_gate_read(row["result"]))

        def lookup(word, name):
            return GateReadback(returned, name, sx._kind(word, name, plan))

        solver = GateReadback(returned, None, "solver")
        snapshot = gate.read_snapshot(lookup, solver, plan.gate_inputs)
        observed = gate.gate_record(
            gate.classify(None, snapshot, plan.gate_inputs), None
        )
    if observed is None or spec_manifest.canonical_json(
        observed
    ) != spec_manifest.canonical_json(record):
        raise ValueError(
            "the saved stage-1 record disagrees with the canonical gate observations"
        )


def stage1_shape(record, inputs):
    return (
        isinstance(record, dict)
        and set(record) == set(gate.RECORD_KEYS)
        and stage1_hidden(record.get("hidden"), inputs)
        and all(
            record[key] is None for key in ("slacks", "scaled_slacks", "slack_errors")
        )
        and record["plausibility_flags"] == []
    )


def measure(session, data, directory, bounds, journal, summary, clock, sleep):
    d1_error = None
    returned = None
    journal.gate_inputs = data.plan.gate_inputs
    try:
        with journal.block("d1"), d1_oracle_copy(data):
            returned = sx.run_d1(
                session,
                data.plan,
                out_dir=directory,
                timeouts=bounds.d1,
                log=journal.log,
                clock=clock,
                sleep=sleep,
            )
    except Exception as error:
        d1_error = error
    gate_path = directory / sp.GATE_RECORD_FILE
    gate_record = spec_manifest.load_json(gate_path) if gate_path.is_file() else None
    summary["gate"] = gate_record
    if isinstance(returned, sx.D1Result):
        summary["returned_d1"] = {
            "status": returned.status,
            "failure_label": returned.failure_label,
            "stopped_at": returned.stopped_at,
            "verdict": returned.verdict,
        }
    base = directory / sp.BASE_CASE_FILE
    if not isinstance(gate_record, dict) or gate_record.get("status") != "ok":
        if base.exists():
            raise Refusal(
                Exit.INCOMPLETE,
                "a base file exists without a successful stage-1 record",
            )
        if d1_error:
            raise d1_error
        if journal.deadlines:
            raise Refusal(Exit.DEADLINE, "a session deadline ended D1")
        if (
            not stage1_shape(gate_record, data.plan.gate_inputs)
            or gate_record.get("status") != "failed"
            or gate_record.get("failure_label") not in gate.FAILURE_LABELS
        ):
            raise Refusal(
                Exit.INCOMPLETE, "D1 returned without an observable gate outcome"
            )
        try:
            failed_record = spec_manifest.load_json(directory / sp.D1_RECORD_FILE)
            match = spec_manifest.load_json(directory / sp.MATCH_REPORT_FILE)
            checked_record(
                data,
                failed_record,
                None,
                gate_record,
                directory,
                bounds,
                journal,
                returned,
                match,
            )
            if (
                not isinstance(match, dict)
                or match.get("verdict") != "failed"
                or spec_manifest.canonical_json(match.get("hidden"))
                != spec_manifest.canonical_json(gate_record["hidden"])
            ):
                raise ValueError(
                    "the failed match disagrees with the failed stage-1 gate"
                )
        except (OSError, ValueError, TypeError, KeyError) as error:
            raise Refusal(
                Exit.INCOMPLETE, f"inconsistent failed stage-1 evidence: {error}"
            ) from error
        return Exit.GATE

    # A failed snapshot/match after a successful gate must still reach the validator.
    if session.case is None or session.held:
        if d1_error:
            raise d1_error
        raise Refusal(Exit.INCOMPLETE, "the gated case is unavailable for validation")
    try:
        with journal.block("validator"), session.deadline(bounds.caller_s):
            report, coverage = validation(session, data, journal.log)
    except Exception as error:
        dump_new(
            directory / "validator_report.json",
            {
                "outcome": "validator did not return",
                "type": type(error).__name__,
                "detail": str(error),
            },
        )
        raise
    dump_new(directory / "validator_report.json", report)
    summary["validator"] = coverage
    if d1_error:
        raise d1_error
    if (
        gate_record.get("failure_label") is not None
        or not stage1_shape(gate_record, data.plan.gate_inputs)
        or not base.is_file()
        or base.stat().st_size == 0
    ):
        raise Refusal(Exit.INCOMPLETE, "the gate and the saved base do not agree")
    try:
        record = spec_manifest.load_json(directory / sp.D1_RECORD_FILE)
        match = spec_manifest.load_json(directory / sp.MATCH_REPORT_FILE)
        gated = spec_manifest.read_manifest(directory / sp.GATED_MANIFEST_FILE)
    except (OSError, ValueError) as error:
        raise Refusal(
            Exit.INCOMPLETE, f"a gated output cannot be read: {error}"
        ) from error
    try:
        if not isinstance(match, dict):
            raise ValueError("the stored match report is not a JSON object")
        checked_record(
            data,
            record,
            gated,
            gate_record,
            directory,
            bounds,
            journal,
            returned,
            match,
        )
        summary["d1_saved_base_size"] = record["base_case"]["size"]
        summary["match"] = checked_match(data, record, match)
    except (ValueError, TypeError, KeyError, AttributeError, IndexError) as error:
        raise Refusal(Exit.INCOMPLETE, f"malformed D1 evidence: {error}") from error
    code, summary["acceptance"] = classify_evidence(summary["match"], coverage)
    return code


def error_code(error):
    if isinstance(error, Refusal):
        return error.code
    if isinstance(error, StartRefused):
        return Exit.START_REFUSED
    if isinstance(error, SessionTimeout):
        return Exit.DEADLINE
    if isinstance(
        error, (sp.SpecificationError, completion_exec.CompletionError)
    ) or gate.is_com_error(error):
        return Exit.PROTOCOL
    if isinstance(error, (OSError, ValueError)):
        return Exit.INCOMPLETE
    return Exit.CLEANUP


def end_code(code, *, integrity_failed=False, watchdog=False, cleanup_failed=False):
    if integrity_failed:
        return Exit.INTEGRITY
    if watchdog:
        return Exit.WATCHDOG
    if cleanup_failed:
        return Exit.CLEANUP
    return code


def execute_standin(
    data,
    run_root,
    log_dir,
    world,
    sampler,
    *,
    bounds=PROPOSED,
    watchdog_timer=threading.Timer,
    phase_timer=threading.Timer,
    hard_exit=None,
):
    """Exercise the proposed runner only with the existing guarded completed-case world.

    The live CLI cannot reach this path. Both output directories belong to the
    test's temporary folder. A future live run needs the recorded rulings, a new
    reviewed entry point, new digest, completed gate and one-run authorization.
    """
    from tests.optim import standin_completed_case as st

    if not isinstance(world, st.CompletedCase) or not isinstance(
        world.table, st.StandinTable
    ):
        raise Refusal(
            Exit.CONFIGURATION,
            "a completed-case stand-in and its fake table are required",
        )
    temp = Path(tempfile.gettempdir()).resolve()
    if any(temp not in Path(out).resolve().parents for out in (run_root, log_dir)):
        raise Refusal(
            Exit.CONFIGURATION,
            "the synthetic outputs must be in a test temporary folder",
        )
    return _execute(
        data,
        run_root,
        log_dir,
        sampler,
        bounds=bounds,
        table=world.table,
        dispatch=world.dispatch,
        sleep=world.clock.sleep,
        clock=world.clock,
        session_timer=world.timers,
        watchdog_timer=watchdog_timer,
        phase_timer=phase_timer,
        hard_exit=hard_exit or (lambda _code: None),
        source="stand-in",
    )


def _execute(
    data,
    run_root,
    log_dir,
    sampler,
    *,
    bounds,
    table,
    dispatch,
    sleep,
    clock,
    session_timer,
    watchdog_timer,
    hard_exit,
    source,
    preflight_started=None,
    registration_uuid=None,
    phase_timer=threading.Timer,
):
    """Shared orchestration. Every process, dispatch and timing dependency is explicit."""
    bounds.check(len(data.plan.closure_order))
    started_wall = time.monotonic() if preflight_started is None else preflight_started
    run_cutoff = started_wall + bounds.watchdog_s

    def preflight_left():
        return bounds.preflight_s - (time.monotonic() - started_wall)

    # A preflight timeout owns no HYSYS process. A failed census leaves no reservation.
    with wall_stage(
        "preflight",
        preflight_left(),
        lambda _step: hard_exit(int(Exit.WATCHDOG)),
        factory=phase_timer,
        stop_before_dispatch=True,
    ):
        check_hashes(data.paths, data.hashes)
        require_d1_sources()
        if not census(table).may_start:
            raise Refusal(Exit.START_REFUSED, "pre-start census refused")
        run_root, log_dir = Path(run_root), Path(log_dir)
        work = run_root / "run3"
        run_id = new_run_id()
        d1 = sp.d1_out_dir(run_root, run_id)
        if work.exists() or d1.exists() or log_dir.exists():
            raise Refusal(
                Exit.CONFIGURATION, "this run or log directory already exists"
            )
        run_root.mkdir(parents=True, exist_ok=True)
        work.mkdir()  # one-run reservation
        log_dir.mkdir(parents=True)
        journal = Journal(log_dir)
    summary = {
        "run_id": run_id,
        "evidence": source,
        "requires_matching_child_exit": True,
        "inputs": data.hashes,
        "d1_source_sha256": dict(D1_SOURCE_PINS),
        "d1_directory": str(d1),
        "watchdog_s": bounds.watchdog_s,
        "purpose_met": False,
    }
    if registration_uuid is not None:
        summary["registration_uuid"] = registration_uuid
        summary["registered_oracle_copy"] = str(data.oracle_copy)
    session = HysysSession(
        table,
        dispatch,
        visible=False,
        log=journal.log,
        clock=clock,
        sleep=sleep,
        timer=session_timer,
        start_timeout_s=bounds.start_s,
        pid_wait_s=bounds.pid_s,
        quit_wait_s=bounds.quit_s,
        kill_wait_s=bounds.kill_s,
        poll_s=bounds.poll_s,
    )
    monitor = None
    expired = journal.expired
    terminal_lock = threading.Lock()
    finished = False
    emergency_result = {}

    emergency_done = threading.Event()
    termination_claimed = False
    active_stage = None
    tail_exhausted = threading.Event()

    def terminate(code):
        nonlocal termination_claimed
        with terminal_lock:
            if termination_claimed:
                return
            termination_claimed = True
        hard_exit(int(code))

    def end_tail():
        tail_exhausted.set()
        terminate(
            Exit.INTEGRITY
        )  # integrity and ownership could not both be established in the tail

    def expire(cause="whole-run", stage_cutoff=None):
        with terminal_lock:
            if finished or expired.is_set():
                return
            expired.set()
            now = time.monotonic()
            if (
                stage_cutoff is None
                and active_stage is not None
                and now >= active_stage[1]
            ):
                cause, stage_cutoff = active_stage
            due = run_cutoff if stage_cutoff is None else min(run_cutoff, stage_cutoff)
            if due == run_cutoff and now >= run_cutoff:
                cause = "whole-run"
            # A callback that receives CPU late must use the remaining part of the
            # original tail. Even a delayed native/disk operation cannot reset this limit.
            tail_cutoff = min(now, due) + bounds.emergency_s
        emergency = {
            "step": journal.step,
            "alarm": cause,
            "watchdog_s": bounds.watchdog_s,
            "purpose_met": False,
        }
        code = Exit.WATCHDOG
        remaining = tail_cutoff - time.monotonic()
        if remaining <= 0:
            emergency_result.update(
                emergency,
                exit_code=int(Exit.INTEGRITY),
                terminal_limit_s=bounds.emergency_s,
            )
            try:
                end_tail()
            finally:
                emergency_done.set()
            return
        fallback = phase_timer(remaining, end_tail)
        fallback.daemon = True
        fallback.start()
        try:
            pid, started = session.own_pid, session.own_started
            emergency["recorded_owner"] = [pid, started]
            # Never guess the owner of an unlabelled PID during startup.
            if pid is not None and started is not None:
                try:
                    emergency["kill_returned"] = session.processes.kill(pid, started)
                except Exception as error:
                    emergency["kill_error"] = str(error)
            try:
                emergency["after"] = census_record(session.processes)
            except Exception as error:
                emergency["census_error"] = str(error)
            try:
                emergency["inputs"] = integrity(data)
                changed = bool(emergency["inputs"]["problems"])
            except Exception as error:
                changed = True
                emergency["integrity_error"] = str(error)
            if tail_exhausted.is_set():
                emergency["terminal_limit_s"] = bounds.emergency_s
            code = end_code(
                code, integrity_failed=changed or tail_exhausted.is_set(), watchdog=True
            )
            emergency["exit_code"] = int(code)
            if monitor:
                try:
                    emergency["monitor"] = monitor.classify(journal.step)
                except Exception as error:
                    emergency["monitor_error"] = str(error)
            emergency["d1_files_present"] = (
                sorted(p.name for p in d1.iterdir()) if d1.is_dir() else []
            )
            emergency_result.update(emergency)
            # A live, terminal callback cannot return to the normal finalizer.
            dump_new(log_dir / "watchdog.json", emergency)
            write_summary(
                log_dir,
                {
                    "run_id": run_id,
                    "evidence": source,
                    "requires_matching_child_exit": True,
                    "exit_code": int(code),
                    "purpose_met": False,
                    "watchdog": emergency,
                    "d1_directory": str(d1),
                },
                emergency=True,
            )
        finally:
            try:
                if time.monotonic() >= tail_cutoff:
                    end_tail()
                    emergency_result.update(
                        exit_code=int(Exit.INTEGRITY),
                        terminal_limit_s=bounds.emergency_s,
                    )
                else:
                    terminate(code)
            finally:
                fallback.cancel()
                emergency_done.set()

    @contextmanager
    def stage(name, seconds):
        nonlocal active_stage
        with terminal_lock:
            cutoff = time.monotonic() + seconds
            active_stage = (name, cutoff)
        try:
            with wall_stage(
                name,
                seconds,
                lambda label: expire(label, cutoff),
                absolute_cutoff=cutoff,
                factory=phase_timer,
            ):
                yield
        finally:
            with terminal_lock:
                active_stage = None

    timer = watchdog_timer(max(0.0, run_cutoff - time.monotonic()), expire)
    timer.daemon = True
    timer.start()
    code, closed = Exit.CLEANUP, False
    cleanup_errors = []
    try:
        with (
            stage("preflight", preflight_left()),
            journal.block("copy"),
        ):
            oracle_work = work / "probe16_cs4_oracle.json"
            with oracle_work.open("xb") as dst:
                dst.write(data.oracle_bytes)
            read_verified_copy(
                data.paths["oracle_record"], oracle_work, data.hashes["oracle_record"]
            )
            data = replace(data, oracle_copy=oracle_work.resolve())
            summary["oracle_working_copy"] = str(data.oracle_copy)
            copy = work / "completed.hsc"
            with data.paths["case"].open("rb") as src, copy.open("xb") as dst:
                shutil.copyfileobj(src, dst)
            if sha256(copy) != data.hashes["case"]:
                raise Refusal(Exit.INPUT, "the disposable copy differs from run 2")
        with (
            stage("startup", bounds.startup_wall_s),
            journal.block("start"),
        ):
            session.start()
            monitor = ProcessMonitor(sampler, session, journal)
            monitor.start()
        with (
            stage("open", bounds.caller_s),
            journal.block("open"),
            session.deadline(bounds.caller_s),
        ):
            session.open(copy)
            monitor.after_open()
        with (
            stage("recheck", bounds.caller_s),
            journal.block("recheck"),
            session.deadline(bounds.caller_s),
        ):
            recheck(session, data, journal.log)
        scientific_s = (
            data.plan.deadline_total(bounds.d1) + bounds.caller_s + bounds.evidence_s
        )
        with stage("D1, validator and durable evidence", scientific_s):
            code = measure(session, data, d1, bounds, journal, summary, clock, sleep)
    except BaseException as error:
        code = error_code(error)
        summary["error"] = {
            "step": journal.step,
            "type": type(error).__name__,
            "detail": str(error),
        }
    finally:
        # Defer Ctrl+C until the census, integrity hashes and durable summary have been attempted.
        interrupted = []
        old_sigint = None
        if threading.current_thread() is threading.main_thread():
            old_sigint = signal.getsignal(signal.SIGINT)
            signal.signal(
                signal.SIGINT, lambda *_: interrupted.append("interrupt during cleanup")
            )
        # Never release the solver or Close a partly written, held case. Quit by owned PID.
        if session.case is not None and not session.held:
            try:
                with (
                    stage("close", bounds.caller_s),
                    journal.block("close"),
                    session.deadline(bounds.caller_s),
                ):
                    session.close()
                closed = True
            except BaseException as error:
                cleanup_errors.append(f"close: {error}")
        if monitor:
            monitor.stop_event.set()
        with stage("Quit and monitor drain", bounds.shutdown_wall_s):
            try:
                with journal.block("quit"):
                    session.quit()
            except BaseException as error:
                cleanup_errors.append(f"quit: {error}")
            if monitor:
                try:
                    monitor.stop()
                    summary["deadline_classifications"] = [
                        monitor.classify(item["step"], item["seconds"])
                        for item in journal.deadlines
                    ]
                except BaseException as error:
                    cleanup_errors.append(f"monitor: {error}")
        try:
            with stage(
                "terminal census, integrity and publication", bounds.final_wall_s
            ):
                summary["deadline_events"] = journal.deadlines
                try:
                    summary["census_after"] = census_record(table)
                    if not summary["census_after"]["may_start"]:
                        cleanup_errors.append("the final census is not clear")
                except BaseException as error:
                    cleanup_errors.append(f"census: {error}")
                changed = True
                try:
                    summary["inputs_after"] = integrity(data)
                    changed = bool(summary["inputs_after"]["problems"])
                except BaseException as error:
                    cleanup_errors.append(f"input integrity: {error}")
                if (
                    closed
                    and isinstance(summary.get("gate"), dict)
                    and summary["gate"].get("status") == "ok"
                ):
                    base = d1 / sp.BASE_CASE_FILE
                    try:
                        with base.open("rb") as saved:
                            size = os.fstat(saved.fileno()).st_size
                            digest = hashlib.file_digest(saved, "sha256").hexdigest()
                            if size != os.fstat(saved.fileno()).st_size:
                                raise ValueError(
                                    "the saved base changed while hashing after Close"
                                )
                        if not size:
                            raise ValueError("the saved base is empty after Close")
                        summary["base_after_close"] = {"sha256": digest, "size": size}
                        recorded = summary.get("d1_saved_base_size")
                        if recorded is None:
                            # A post-save scientific failure can still have a retained D1 size.
                            saved_record = spec_manifest.load_json(
                                d1 / sp.D1_RECORD_FILE
                            )
                            recorded = recorded_base_size(saved_record, d1)
                        if size != recorded:
                            raise ValueError(
                                f"saved base has {size} bytes after Close; D1 recorded {recorded}"
                            )
                    except (ValueError, OSError) as error:
                        summary.setdefault("base_after_close", {})["problem"] = str(
                            error
                        )
                        if code in (Exit.ACCEPTED, Exit.MISMATCH, Exit.INCOMPLETE):
                            code = Exit.INCOMPLETE
                            acceptance = summary.setdefault(
                                "acceptance", {"missing": [], "failed": []}
                            )
                            acceptance["missing"].append(
                                "readable nonempty base after Close"
                            )
                            acceptance["complete"] = False
                cleanup_errors.extend(interrupted)

                def outcome():
                    return end_code(
                        code,
                        integrity_failed=changed
                        or tail_exhausted.is_set()
                        or emergency_result.get("exit_code") == Exit.INTEGRITY,
                        watchdog=expired.is_set(),
                        cleanup_failed=bool(cleanup_errors),
                    )

                result = outcome()
                summary["cleanup_errors"] = cleanup_errors
                summary["exit_code"] = int(result)
                summary["purpose_met"] = result in (
                    Exit.ACCEPTED,
                    Exit.MISMATCH,
                ) and bool(summary.get("acceptance", {}).get("complete"))
                try:
                    if not expired.is_set():
                        write_summary(log_dir, summary)
                except (ValueError, OSError) as error:
                    cleanup_errors.append(f"normal summary publication: {error}")
                try:
                    journal.stream.close()
                except OSError as error:
                    cleanup_errors.append(f"journal close: {error}")
            # Finalize only after the terminal stage has settled. A late timer and
            # the return path arbitrate by the same monotonic cutoff with no I/O under the lock.
            with terminal_lock:
                overdue = time.monotonic() >= run_cutoff
                if not expired.is_set() and not overdue:
                    finished = True
            if overdue:
                expire()
            if expired.is_set():
                emergency_done.wait()
                summary["watchdog"] = dict(emergency_result)
            code = outcome()
            summary.update(
                exit_code=int(code),
                purpose_met=summary["purpose_met"]
                and code in (Exit.ACCEPTED, Exit.MISMATCH),
            )
        finally:
            timer.cancel()
            if old_sigint is not None:
                signal.signal(signal.SIGINT, old_sigint)
    return code, summary


# This profile belongs only to Haochen's registered Run 3. The 6,200 s
# later-review referral point does not extend the approved execution deadline.
LIVE_PROFILE = PROPOSED
LIVE_RUN_ROOT = ROOT / "runs/m1_cs4"
LIVE_LOG_ROOT = Path("C:/work/S2S_codex_work/runs")
LIVE_MARKER = Path(
    "C:/Users/haoch/AppData/Local/Claude-Data/claude_pzs8sxrjxfjjc/"
    "side-session-notes/local_32b3db0d-3163-4422-8584-e6563abb5390/HYSYS_RUN_IN_PROGRESS.md"
)


def registration_path(value):
    """Accept only the literal host path, without a redirect or a second file name."""
    path = Path(value).absolute()
    if ".." in path.parts or path.resolve() != path:
        raise Refusal(Exit.CONFIGURATION, f"redirected registration path: {path}")
    for item in (path, *path.parents):
        try:
            meta = item.lstat()
        except FileNotFoundError:
            continue
        except OSError as error:
            raise Refusal(
                Exit.CONFIGURATION, f"cannot inspect {item}: {error}"
            ) from error
        if (
            stat.S_ISLNK(meta.st_mode)
            or getattr(meta, "st_file_attributes", 0)
            & stat.FILE_ATTRIBUTE_REPARSE_POINT
            or (stat.S_ISREG(meta.st_mode) and meta.st_nlink != 1)
        ):
            raise Refusal(Exit.CONFIGURATION, f"aliased registration path: {item}")
    return path


def unreserved_run():
    if registration_path(LIVE_RUN_ROOT / "run3").exists():
        raise Refusal(Exit.CONFIGURATION, "a run-3 reservation already exists")


def marker_claim(log_dir, oracle_copy, registration_uuid):
    """Bind the driver, external record, protocol path and UUID to one open marker."""
    if (
        not log_dir
        or not oracle_copy
        or not re.fullmatch(
            r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}",
            registration_uuid or "",
        )
    ):
        raise Refusal(Exit.CONFIGURATION, "missing or invalid one-run registration")
    log_dir = registration_path(log_dir)
    registration = log_dir.parent
    if (
        log_dir.name != "protocol"
        or registration.parent != registration_path(LIVE_LOG_ROOT)
        or re.fullmatch(r"x2_run3_[0-9]{8}T[0-9]{9}", registration.name) is None
        or not registration.is_dir()
        or log_dir.exists()
        or registration_path(oracle_copy) != registration / "probe16_cs4_oracle.json"
    ):
        raise Refusal(Exit.CONFIGURATION, "invalid or previously used run registration")
    unreserved_run()
    try:
        lines = (
            registration_path(LIVE_MARKER).read_text(encoding="utf-8-sig").splitlines()
        )
    except OSError as error:
        raise Refusal(
            Exit.CONFIGURATION, f"the one-run marker cannot be read: {error}"
        ) from error
    expected = [
        f"Haochen started M1 run 3 in {registration.name}.",
        f"script_sha256={sha256(Path(__file__))}",
        f"log_dir={registration}",
        f"registration_uuid={registration_uuid}",
        f"record_sha256={PINS['oracle_record']}",
    ]
    if lines != expected:
        raise Refusal(
            Exit.CONFIGURATION,
            "the marker does not name this run's script, UUID and record, or it already ended",
        )
    return log_dir


def native_bindings():
    """Opened only by a separately released, registered run. No DispatchEx here:
    HysysSession.start owns the start check, timed dispatch and PID identity."""
    from sketch2sim.optim.hysys import WindowsProcessTable
    from tools.hysys_probes.hysys_cs4_run2_d0 import WinSampler

    return dict(
        sampler=WinSampler(),
        table=WindowsProcessTable(timeout_s=LIVE_PROFILE.native_query_s),
        dispatch=None,
        sleep=time.sleep,
        clock=time.monotonic,
        session_timer=threading.Timer,
        watchdog_timer=threading.Timer,
        hard_exit=os._exit,
        source="HYSYS",
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--check-inputs", action="store_true", help="read and compile the pinned inputs"
    )
    mode.add_argument(
        "--check-ready",
        action="store_true",
        help="verify inputs, bounds and absence of an active or past run",
    )
    mode.add_argument(
        "--run",
        action="store_true",
        help="one execution with Haochen's registered host marker",
    )
    parser.add_argument(
        "--log-dir", type=Path, help="reserved for a reviewed live entry"
    )
    parser.add_argument(
        "--oracle-copy", type=Path, help="distinct verified copy of P16's record"
    )
    parser.add_argument(
        "--registration-uuid", help="one-run UUID from Haochen's marker"
    )
    args = parser.parse_args(argv)
    if not args.check_inputs and LIVE_PROFILE is None:
        print(json.dumps({"ready": False, "reason": "no released Run 3 profile"}))
        return int(Exit.CONFIGURATION)
    try:
        started_wall = time.monotonic()
        if args.run:
            # Before any HYSYS ownership exists, immutable inputs, registration
            # and native binding initialization share the preflight phase's budget.
            with wall_stage(
                "registered preflight",
                LIVE_PROFILE.preflight_s,
                lambda _: os._exit(int(Exit.WATCHDOG)),
                stop_before_dispatch=True,
            ):
                log_dir = marker_claim(
                    args.log_dir, args.oracle_copy, args.registration_uuid
                )
                data = prepare(oracle_copy=args.oracle_copy)
                LIVE_PROFILE.check_live(len(data.plan.recycles))
                bindings = native_bindings()
        else:
            if args.log_dir is not None or args.registration_uuid is not None:
                raise Refusal(
                    Exit.CONFIGURATION, "registration arguments belong to --run"
                )
            review_copy = registration_path(args.oracle_copy or DEFAULT_ORACLE_COPY)
            if review_copy != DEFAULT_ORACLE_COPY:
                raise Refusal(
                    Exit.CONFIGURATION,
                    "the check requires the reviewed P16 working copy",
                )
            data = prepare(oracle_copy=review_copy)
            if LIVE_PROFILE is not None:
                LIVE_PROFILE.check_live(len(data.plan.recycles))
        if not args.check_inputs:
            if args.check_ready:
                unreserved_run()
                if registration_path(LIVE_MARKER).exists():
                    raise Refusal(
                        Exit.CONFIGURATION,
                        "a live marker already exists",
                    )
                print(json.dumps({"ready": True, "start_requires_his_marker": True}))
                return 0
            code, summary = _execute(
                data,
                LIVE_RUN_ROOT,
                log_dir,
                bounds=LIVE_PROFILE,
                preflight_started=started_wall,
                registration_uuid=args.registration_uuid,
                **bindings,
            )
            print(
                json.dumps(
                    {
                        "exit_code": int(code),
                        "purpose_met": summary["purpose_met"],
                        "log": str(log_dir),
                    }
                )
            )
            return int(code)
    except Refusal as error:
        print(str(error), file=sys.stderr)
        return int(error.code)
    print(
        json.dumps(
            {
                "sha256": data.hashes,
                "registry_canonical_sha256": data.plan.inputs["registry_sha256"],
                "stage_order": [b.name for b in data.plan.blocks],
                "measured_tolerances": len(data.oracle.tolerances),
                "first_execution_or_recorded": sp.FIRST_EXECUTIONS_RUN3,
                "since_verified": data.plan.since_verified,
                "d1_source_sha256": dict(D1_SOURCE_PINS),
                "live_ready": LIVE_PROFILE is not None,
                "effective_d1_version": data.plan.inputs["base_key_inputs"][
                    "d1_version"
                ],
                "emergency_tail_s": PROPOSED.emergency_s,
                "terminal_budget_s": PROPOSED.watchdog_s + PROPOSED.emergency_s,
                "proposed_watchdog_floor_s": PROPOSED.floor(len(data.plan.recycles)),
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
