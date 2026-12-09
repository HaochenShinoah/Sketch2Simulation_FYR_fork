"""Route A worker and independent science replay for the owner's private Run 2a host.

Importing this module starts nothing. The host supplies an authenticated process-bound
control channel, the G1 session factory and the externally enforced absolute clocks.
The two entry points never write an owner receipt, manipulate a marker or publish a base.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import shutil
import time
from contextlib import ExitStack, contextmanager
from pathlib import Path
from uuid import uuid4

from sketch2sim.optim.m2_invocation import safe, stable_reader
from tools.hysys_probes import hysys_cs4_run2a_qualification as science
from tools.hysys_probes.run2a_linked_controls import identity as controlling_unknown

OUTPUTS = (
    "base.hsc",
    "d1_record.json",
    "gate_record.json",
    "match_report.json",
    "spec_manifest.json",
)
HISTORICAL_REGISTER_SHA = (
    "67b4ea56fbbfda9eb3839149a4e292ecb59261de201f91ee1495dbe7e9c99f9b"
)
require = science.require


def _raw(value):
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False
    ).encode("ascii")


def _snapshot(value):
    return json.loads(_raw(value))


def _digest(value):
    return hashlib.sha256(_raw(value)).hexdigest()


def _integer(value):
    return type(value) is int and value > 0


def _before(deadline):
    require(
        type(deadline) in (int, float)
        and math.isfinite(deadline)
        and time.monotonic() < deadline,
        "Private worker deadline missing or expired",
        9,
    )


class _Lease:
    """Check the channel's original grant before and after a potentially blocking call."""

    def __init__(self, control, role):
        self.control = control
        self.claim = _snapshot(control.admit(role))
        self.active = []
        self.owned = None
        self.session = None
        self.transition_cutoff = None
        self.case_name_observation = None
        self.stage_name = "admission"
        claim = self.claim
        require(
            isinstance(claim, dict)
            and claim.get("role") == role
            and claim.get("profile") == science.PROFILE,
            "Missing or foreign private Run 2a admission",
        )
        science.study_uuid(claim["registration_uuid"])
        require(
            isinstance(claim["d1_run_id"], str)
            and re.fullmatch(r"[0-9]{8}T[0-9]{6}Z-[0-9a-f]{6}", claim["d1_run_id"]),
            "Invalid registered D1 identity",
        )
        actor, supervisor, worker = (
            claim[k] for k in ("actor_pid", "supervisor_pid", "worker_pid")
        )
        require(
            all(_integer(n) for n in (actor, supervisor, worker))
            and actor == os.getpid()
            and worker != supervisor
            and (
                (actor == worker)
                if role == "worker"
                else (actor not in (worker, supervisor))
            ),
            "Wrong private process for the registered role",
        )
        self.limit = claim["main_cutoff"]
        self.check()
        register = claim["materials"]["register"]
        require(
            set(claim["materials"]) == set(science.material_paths())
            and Path(register["path"]) == science.material_paths()["register"]
            and register["sha256"]
            == claim["full_study_register_sha256"]
            == science.PINS["register"]
            and register["sha256"] != HISTORICAL_REGISTER_SHA,
            "The reviewed prospective full-study modelling register is required",
        )

    def check(self, cutoff=None):
        end = self.active[-1] if self.active else self.limit
        if cutoff is not None:
            end = min(end, cutoff)
        _before(end)
        require(
            self.control.check(self.claim["registration_uuid"], self.claim["role"])
            is True,
            "Registered private lease revoked or unverified",
            9,
        )
        _before(end)

    def call(self, operation, *args):
        self.check()
        result = operation(*args)
        self.check()
        return result

    @contextmanager
    def stage(self, name, session):
        previous = self.stage_name
        self.stage_name = name
        primary = None
        try:
            handoff = (
                self.active[-1]
                if self.active
                else (self.transition_cutoff or self.limit)
            )
            self.check(handoff)
            width = (science.STAGE_SECONDS | science.SUBSTAGE_SECONDS)[name]
            parent = self.active[-1] if self.active else self.limit
            if session is not None and self.owned is not None:
                # Do this before arming any native watchdog via the host callback.
                self.generation(session, self.owned, cutoff=handoff)
            self.check(handoff)
            with self.control.stage(name, session, handoff_cutoff=handoff) as cutoff:
                try:
                    self.check(handoff)
                    _before(cutoff)
                    require(
                        cutoff <= parent and cutoff - time.monotonic() <= width,
                        "Host stage exceeds its registered parent or duration",
                        9,
                    )
                    self.active.append(cutoff)
                    try:
                        self.check()
                        if session is not None and self.owned is not None:
                            self.generation(session, self.owned, cutoff=handoff)
                        # The new clock starts authorizing ordinary work only once
                        # the complete handoff has been observed within the old clock.
                        self.check(handoff)
                        yield cutoff
                        self.check()
                    finally:
                        self.active.pop()
                except BaseException as error:
                    primary = error
                    raise
            if primary is not None:
                raise primary
            self.check(cutoff)
            if not self.active:
                self.transition_cutoff = cutoff
        except BaseException as secondary:
            problem = primary if primary is not None else secondary
            if not hasattr(problem, "run2a_worker_stage"):
                problem.run2a_worker_stage = name
            if primary is not None and secondary is not primary:
                science._additional_failure(
                    primary, "leaving worker stage " + name, secondary
                )
                raise primary
            raise
        finally:
            self.stage_name = previous

    def generation(self, session, pair=None, *, cutoff=None):
        current = session.own_pid, session.own_started
        require(
            all(_integer(n) for n in current)
            and current[0]
            not in (self.claim["worker_pid"], self.claim["supervisor_pid"])
            and (self.session is None or self.session is session)
            and (pair is None or current == pair),
            "G1 generation missing or changed",
            9,
        )
        self.check(cutoff)
        verified = self.control.generation(self.claim["registration_uuid"], *current)
        self.check(cutoff)
        require(verified is True, "Private generation handoff unverified", 9)
        return current


def _common(claim):
    study = science.STUDY
    return {
        "profile": science.PROFILE,
        "registration_uuid": claim["registration_uuid"],
        "d1_run_id": claim["d1_run_id"],
        "d1_dir": str(study / "d1" / claim["d1_run_id"]),
        "attempt_dir": str(study / "run2a"),
        "reference_copy": str(science.material_paths()["reference"]),
        "materials": _snapshot(claim["materials"]),
    }


def _context(common, phase, copy, source):
    path = Path(common["attempt_dir"]) / (
        "d0_copy.hsc" if phase == "producer" else "persistence/reopen_check.hsc"
    )
    return {
        **common,
        "phase": phase,
        "opening_id": str(uuid4()),
        "opened_path": str(path),
        "open_identity": copy,
        "source_case_identity": source,
    }


def _file_id(receipt):
    return receipt["device"], receipt["file_id"]


def _hold(stack, path, expected):
    stream = stack.enter_context(stable_reader(path))
    actual = science.file_receipt(stream)
    require(
        science.science.same(actual, science.science.identity(expected)),
        f"File identity or bytes changed: {path}",
    )
    return stream


def _hold_outputs(lease, holds, directory, producer):
    outputs = producer["d1_outputs"]
    require(
        set(outputs) == set(OUTPUTS)
        and set(p.name for p in safe(directory).iterdir()) == set(OUTPUTS)
        and producer["saved_case_sha256"] == outputs["base.hsc"]["sha256"]
        and len({_file_id(item) for item in outputs.values()}) == len(OUTPUTS),
        "Incomplete, aliased or extra D1 outputs",
    )
    for name in OUTPUTS:
        lease.call(_hold, holds, directory / name, outputs[name])
    return outputs


def _independent_copy(stack, src, dest, expected):
    source = _hold(stack, src, expected)
    safe(dest.parent).mkdir()
    source.seek(0)
    with safe(dest).open("xb") as target:
        shutil.copyfileobj(source, target)
        target.flush()
        os.fsync(target.fileno())
        original = science.science.file_identity(target)
    receipt = {**original, "sha256": expected["sha256"]}
    require(
        original["size"] == expected["size"]
        and _file_id(original) != _file_id(expected),
        "Reopening is not an independent byte-matched copy",
    )
    _hold(stack, dest, receipt)
    return receipt


def _check_native_name(raw, path):
    require(
        isinstance(raw, str)
        and Path(raw).is_absolute()
        and Path(raw) == path
        and safe(Path(raw)) == path,
        "Returned case FullName differs from the registered copy",
        9,
    )


def _raw_name(value):
    """Keep the exact BSTR, null or scalar without dispatching foreign COM objects."""
    if value is None or type(value) in (str, int, bool):
        return value
    if type(value) is float:
        return value if math.isfinite(value) else value.hex()
    if type(value) is bytes:
        return {"hex": value.hex()}
    return {"unrepresentable_native_type": type(value).__name__}


def _attach(lease, session, pair, ctx, earlier=None):
    observed = {
        "phase": ctx["phase"],
        "opening_id": ctx["opening_id"],
        "expected_path": ctx["opened_path"],
        "status": "not_read",
    }
    lease.case_name_observation = observed
    lease.generation(session, pair)
    require(session.case is None, "Another case is already open", 9)
    path = safe(Path(ctx["opened_path"]))
    case = lease.call(session.open, path)
    require(
        case is not None and session.case is case and session.case_path == path,
        "Wrong session Open handle",
        9,
    )
    # First use on the solved cs4 in these openings. The V11 _SimulationCase
    # interface declares FullName; no prior physical verification is claimed.
    lease.check()
    try:
        fullname = case.FullName
    except BaseException as error:
        observed.update(status="read_error", error=science.failure_evidence(error))
        raise
    # Retain the returned bytes/text representation even when its deadline,
    # type, path, later identity check or ordinary journal subsequently fails.
    observed.update(
        status="returned", raw_type=type(fullname).__name__, raw=_raw_name(fullname)
    )
    lease.check()
    _check_native_name(fullname, path)
    ctx["native_full_name"] = fullname
    acquired = lease.call(controlling_unknown, case)
    require(
        acquired is not None and (earlier is None or acquired != earlier),
        "Case reopen reused the original controlling IUnknown",
        9,
    )
    lease.generation(session, pair)
    return case, acquired


def _close(lease, session, pair, case, identity):
    lease.generation(session, pair)
    require(
        session.case is case
        and lease.call(controlling_unknown, session.case) == identity,
        "Refusing to close an unverified case handle",
        9,
    )
    lease.call(
        session.close
    )  # HysysSession.close calls the acquired case.Close(False).
    require(session.case is None, "Close(False) did not release the current case", 9)
    lease.generation(session, pair)


class _Channel:
    def __init__(self, lease):
        self.lease = lease
        self.hash = hashlib.sha256()
        self.count = 0

    def write(self, name, value):
        pair = _raw([name, value]) + b"\n"
        self.lease.call(self.lease.control.record, name, json.loads(pair)[1])
        self.hash.update(pair)
        self.count += 1

    def science(self, name, value):
        self.lease.call(self.lease.control.science, name, _snapshot(value))

    def proof(self):
        return {"count": self.count, "sha256": self.hash.hexdigest()}


def _header(lease):
    return {
        key: lease.claim[key]
        for key in (
            "profile",
            "registration_uuid",
            "d1_run_id",
            "worker_pid",
            "supervisor_pid",
        )
    }


def _opening_evidence(ctx, pair, distinct):
    return {
        "phase": ctx["phase"],
        "opening_id": ctx["opening_id"],
        "expected_path": ctx["opened_path"],
        "full_name": ctx["native_full_name"],
        "identity": ctx["open_identity"],
        "owner": list(pair),
        "case_identity": "distinct_IUnknown" if distinct else "anchored_IUnknown",
    }


def _close_evidence(ctx, pair):
    return {
        "phase": ctx["phase"],
        "opening_id": ctx["opening_id"],
        "owner": list(pair),
        "save": False,
    }


def _saved_evidence(producer, reopened):
    return {
        "saved_path": str(Path(reopened["d1_dir"]) / "base.hsc"),
        "saved": producer["d1_outputs"]["base.hsc"],
        "copy_path": reopened["opened_path"],
        "copy": reopened["open_identity"],
    }


def _receipt(envelope, phase, ctx, report):
    return {
        **envelope,
        "phase": phase,
        "context": _snapshot(ctx),
        "report": _snapshot(report),
    }


@contextmanager
def _worker_holds():
    """Releasing file custody must never replace an earlier native or evidence failure."""
    holds = ExitStack()
    try:
        yield holds
    except BaseException as primary:
        try:
            holds.close()
        except BaseException as secondary:
            science._additional_failure(
                primary, "releasing worker file custody", secondary
            )
        raise
    else:
        holds.close()


def _run(lease, session_factory):
    channel = _Channel(lease)
    header = _header(lease)
    common = _common(lease.claim)
    d1 = Path(common["d1_dir"])
    saved = d1 / "base.hsc"
    with _worker_holds() as holds:
        with lease.stage("route_a_custody", None):
            data = holds.enter_context(science.prepare_inputs(common))
            require(
                not safe(d1).exists(), "D1 output already exists before native startup"
            )
            initial = science.science.identity(lease.claim["producer_copy"])
            origin = data.files["case"]
            require(
                initial["sha256"] == origin["sha256"]
                and initial["size"] == origin["size"]
                and _file_id(initial) != _file_id(origin),
                "Private D0 copy is not distinct or byte-matched",
            )
            ctx = _context(common, "producer", initial, origin)
            _hold(holds, Path(ctx["opened_path"]), initial)
            require(
                not safe(Path(common["attempt_dir"]) / "persistence").exists(),
                "Existing persistence path before native startup",
            )
            channel.write("worker_admitted", header)
        with lease.stage("start", None):
            session = lease.call(session_factory)
            require(
                session.case is None
                and session.app is None
                and session.own_pid is None
                and session.own_started is None,
                "Session factory must return a dormant private G1 session",
                9,
            )
            lease.call(session.start)
            pair = lease.generation(session)
            lease.owned, lease.session = pair, session
            channel.write("generation_owned", list(pair))
        with lease.stage("producer_open", session):
            first, first_identity = _attach(lease, session, pair, ctx)
            channel.write("producer_opened", _opening_evidence(ctx, pair, False))
        producer = science.build_producer(
            session,
            context=_snapshot(ctx),
            data=data,
            log=channel.science,
            stage=lease.stage,
        )
        with lease.stage("producer_close", session):
            outputs = _hold_outputs(lease, holds, d1, producer)
            channel.write(
                "producer_report", _receipt(header, "producer", ctx, producer)
            )
            _close(lease, session, pair, first, first_identity)
            channel.write("producer_closed", _close_evidence(ctx, pair))
        with lease.stage("saved_custody", None):
            source = outputs["base.hsc"]
            require(
                _file_id(source) not in (_file_id(initial), _file_id(origin)),
                "Saved D1 aliases a D0 file",
            )
            copy_path = Path(common["attempt_dir"]) / "persistence/reopen_check.hsc"
            copy = lease.call(_independent_copy, holds, saved, copy_path, source)
            require(
                _file_id(copy) not in (_file_id(initial), _file_id(origin)),
                "Disposable copy aliases D0",
            )
            reopened = _context(common, "reopened", copy, source)
            channel.write("saved_copy", _saved_evidence(producer, reopened))
        with lease.stage("reopen", session):
            second, second_identity = _attach(
                lease, session, pair, reopened, first_identity
            )
            channel.write("reopened_opened", _opening_evidence(reopened, pair, True))
        qualification = science.qualify_reopening(
            session,
            producer=producer,
            producer_context=_snapshot(ctx),
            context=_snapshot(reopened),
            data=data,
            log=channel.science,
            stage=lease.stage,
        )
        with lease.stage("reopened_close", session):
            channel.write(
                "qualification_report",
                _receipt(header, "reopened", reopened, qualification),
            )
            _close(lease, session, pair, second, second_identity)
            lease.call(science.check_file, saved, source, source["sha256"])
            lease.call(science.check_file, copy_path, copy, copy["sha256"])
            channel.write("reopened_closed", _close_evidence(reopened, pair))
        with lease.stage("quit", None):
            lease.generation(session, pair)
            require(session.case is None, "Unexpected case before Quit", 9)
            lease.call(session.quit)
            require(
                session.own_pid is None
                and session.own_started is None
                and session.app is None,
                "G1 did not finish its registered generation",
                9,
            )
            channel.write("g1_quit_returned", list(pair))
            # The host retains its own independent locks and process-exit witness.
            # A failure disposing the worker's holds must precede its terminal proof.
            holds.close()
            package = {
                **header,
                "generation": list(pair),
                "producer_context": ctx,
                "reopened_context": reopened,
                "producer": producer,
                "qualification": qualification,
                "worker_journal": channel.proof(),
            }
            lease.call(
                lease.control.record,
                "worker_result",
                {**header, "sha256": _digest(package)},
            )
    return package


def run_registered_worker(control, session_factory):
    """Run once in the admitted science child; all terminal failures propagate to its host."""
    lease = _Lease(control, "worker")
    try:
        return _run(lease, session_factory)
    except BaseException as primary:
        # The host owns the original emergency clock and the proved handles. No
        # fallback Open, Close, Quit, new stage or second solve follows failure.
        try:
            details = science.failure_evidence(primary)
            # G1 can raise while handling an earlier native startup exception.
            # Its implicit exception context has a different meaning from an explicit cause.
            error, seen = primary, {id(primary)}
            contexts = []
            while error.__context__ is not None and id(error.__context__) not in seen:
                error = error.__context__
                contexts.append(science.failure_evidence(error))
                seen.add(id(error))
            if contexts:
                details["implicit_contexts"] = contexts
            failure = {
                **_header(lease),
                "stage": getattr(primary, "run2a_worker_stage", lease.stage_name),
                "first_error": details,
            }
            if lease.case_name_observation is not None:
                primary.run2a_case_full_name = _snapshot(lease.case_name_observation)
                failure["last_case_full_name"] = _snapshot(primary.run2a_case_full_name)
                primary.add_note(
                    "Run 2a case FullName observation "
                    + _raw(primary.run2a_case_full_name).decode("ascii")
                )
            control.record("worker_error", failure)
        except BaseException as secondary:
            science._additional_failure(primary, "publishing worker_error", secondary)
        raise


def verify_worker_record(control, package, journal, *, worker_journal):
    """Verify independently acquired original channels and files in the separate private auditor."""
    lease = _Lease(control, "postflight")
    with lease.stage("postflight", None):
        package = _snapshot(package)
        header = _header(lease)
        require(
            set(package)
            == set(header)
            | {
                "generation",
                "producer_context",
                "reopened_context",
                "producer",
                "qualification",
                "worker_journal",
            }
            and all(science.science.same(package[k], v) for k, v in header.items()),
            "Worker result has a different private registration or schema",
        )
        pair = package["generation"]
        require(
            isinstance(pair, list)
            and len(pair) == 2
            and all(_integer(n) for n in pair)
            and pair[0]
            not in (lease.claim["worker_pid"], lease.claim["supervisor_pid"]),
            "Invalid recorded native generation",
        )
        common = _common(lease.claim)
        first, second = package["producer_context"], package["reopened_context"]
        for ctx in (first, second):
            require(
                all(science.science.same(ctx[k], v) for k, v in common.items()),
                "Case context differs from the independently held admission",
            )
            _check_native_name(ctx["native_full_name"], safe(Path(ctx["opened_path"])))
        require(
            science.science.same(first["open_identity"], lease.claim["producer_copy"]),
            "Worker changed the registered private D0 copy",
        )
        prod, qual = package["producer"], package["qualification"]
        expected = [
            ("worker_admitted", header),
            ("generation_owned", pair),
            ("producer_opened", _opening_evidence(first, pair, False)),
            ("producer_report", _receipt(header, "producer", first, prod)),
            ("producer_closed", _close_evidence(first, pair)),
            ("saved_copy", _saved_evidence(prod, second)),
            ("reopened_opened", _opening_evidence(second, pair, True)),
            ("qualification_report", _receipt(header, "reopened", second, qual)),
            ("reopened_closed", _close_evidence(second, pair)),
            ("g1_quit_returned", pair),
        ]
        digest = hashlib.sha256()
        for event in expected:
            digest.update(_raw(event) + b"\n")
        require(
            science.science.same(
                package["worker_journal"],
                {"count": len(expected), "sha256": digest.hexdigest()},
            ),
            "Terminal worker journal proof differs",
        )
        expected.append(("worker_result", {**header, "sha256": _digest(package)}))
        require(
            science.science.same(list(worker_journal), expected),
            "Original worker journal is incomplete or inconsistent",
        )
        require(
            lease.call(control.ended, lease.claim["registration_uuid"], *pair) is True,
            "Independent private observer cannot verify native exit",
            9,
        )
        with _worker_holds() as holds:
            data = holds.enter_context(science.prepare_inputs(common))
            _hold_outputs(lease, holds, Path(common["d1_dir"]), prod)
            for ctx in (first, second):
                expected_copy = Path(common["attempt_dir"]) / (
                    "d0_copy.hsc" if ctx is first else "persistence/reopen_check.hsc"
                )
                require(
                    Path(ctx["opened_path"]) == expected_copy,
                    "Foreign private case on postflight",
                )
                _hold(holds, expected_copy, ctx["open_identity"])
            result = science.verify_qualification(
                prod,
                qual,
                producer_context=first,
                reopened_context=second,
                data=data,
                journal=list(journal),
            )
        lease.check()
        return result
