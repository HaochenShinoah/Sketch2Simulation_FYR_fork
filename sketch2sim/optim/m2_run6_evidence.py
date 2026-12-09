"""Read the fixed Run 6 owner receipt and project its accepted producer evidence for M2."""

from __future__ import annotations

import hashlib
import json
import math
import os
import platform
import re
import subprocess
import sys
from collections.abc import Callable, Mapping
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass, fields, is_dataclass
from importlib.metadata import version
from pathlib import Path
from types import MappingProxyType, ModuleType

from pydantic import BaseModel

from .m2_invocation import MissingSource, require, safe, signature, stable_reader
from .m2_run4_evidence import D1_ROLES, RUN_ID, UUID4

ROOT = Path(__file__).resolve().parents[2]
HOST = ROOT / "tools/hysys_probes/hysys_owner_conditioned_d1_host.py"
HOST_LOGS = Path("C:/work/S2S_codex_work/runs")
FIRST_E1_HOST = ROOT / "tools/hysys_probes/hysys_owner_first_e1_host.py"
HOST_SHA = "0bfd76ed8ca2d9c9f9f6823f7fa023d04dfe1dbdb347c885d01d65183c36d076"
SCIENCE_SHA = "ef210572c1aff8818faf4ce36138e2c9634683c4599817d96d0fa0da38da8d99"
PROFILE = "run6-cs4-d1-conditioned-persistence-v1"
# An offline qualification of the signed producer's pure plan construction.
# This is independent of the host receipts. The hand-back records its reproduction.
REGISTERED_PLAN_SHA256 = (
    "80b501a6584ff1191f42607094b68ff02c9733d9a9def699da7b5f59dfa355f1"
)
PLANNER_RELEASE = {
    "sketch2sim/__init__.py": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    "sketch2sim/optim/__init__.py": "5bb354b19e0ef3c1821549aef5027eea6a4972eaea2fd0101a3c34c465cd4999",
    "sketch2sim/optim/completion.py": "01d58bb5048983037f712a1c83abe6bde6feb7d72458dfc621edae2954583e17",
    "sketch2sim/optim/completion_exec.py": "0a6f622225c6d6c229f0ac3025f198ef3fa4f65a571769e30e904455f4e39689",
    "sketch2sim/optim/completion_run.py": "0cfa1be7dc4a7a4065e894a5052707c14f7466445d0719b3cf74a8ca96e9bf32",
    "sketch2sim/optim/constraints.py": "1b563c85ab5eb45fae4b8ebd89950667050d424850242a35c4251880964affd7",
    "sketch2sim/optim/design_basis.py": "931cd80e2b82d6352719e506c1059a082082c79291f99f5c1a65478b2840d8f3",
    "sketch2sim/optim/economics.py": "8b070c5560a09b653b9f62a786d5d9f572f30575e9108912ee91513f3c9b8736",
    "sketch2sim/optim/gate.py": "490ad82c566675e9ad81d2c07c8e1b60d25261f35ba432baf95e192744124b0e",
    "sketch2sim/optim/hysys/__init__.py": "0b27c2c59f3bdbafa38e7a5f03383cb70c44cd8a31e0ec3f776c21f5dc83d359",
    "sketch2sim/optim/hysys/com_facts.py": "1e2f2ee77524640bd14a6ce1bccee0eb819385ba5d0a10bd6e472799c6da9dc1",
    "sketch2sim/optim/hysys/processes.py": "3d829044d5bbdeabb07213671a519a6d90dc62a665a782f75ebde403a9a924e1",
    "sketch2sim/optim/hysys/session.py": "f3dc74f3678f29efcc51a2ab7e246aa09798ba1049ba0eef754b935569d780a8",
    "sketch2sim/optim/reactor.py": "d86d6a7bb5455046633dc81b1f4de43e7921deac5dcd234c3ef8c810c683e943",
    "sketch2sim/optim/register.py": "a28926e28c2afb2ccfa72a1449fd975fce27f343eb00ba117834326829244c2b",
    "sketch2sim/optim/run_folder.py": "42fd3ebca705d9b40d41711f857b1170119fef22f77427e631b0bd25fd329226",
    "sketch2sim/optim/settings/__init__.py": "6491bb8ad981527837528510715044238689779f7aa4a53542a0f610cd15823c",
    "sketch2sim/optim/settings/capex_inputs.py": "79c2d0732b872e539a35c06b2c40413f2659f84c44bb2404992bfbbeb5efdc9e",
    "sketch2sim/optim/settings/catalogue.py": "7258778caea380a56a9dbfffcba04f09073ac93179dbeecd860eb14bff7a0d33",
    "sketch2sim/optim/settings/errors.py": "6505d5c47b19c0648048bca03d5a8c3c5782d05f2d3a471af01a0181cb8c72ac",
    "sketch2sim/optim/settings/loader.py": "a09798564dc64518d263602984be7df41c75c64115cbe1685f96298d8fc39fbf",
    "sketch2sim/optim/settings/model.py": "4eb050c4f0d85c72ca5e8c1efbe40359a721dbb337639b811dca5cb7a1e6b022",
    "sketch2sim/optim/settings/workbook.py": "e869f57f1a825052b85f852ad0c0be82f0ef55a6a7c8c48d83ae973af32dd164",
    "sketch2sim/optim/spec_manifest.py": "6215ce9f8ce722360715af657f5ead840a309d2ae5b4e70afdaf565d8653afec",
    "sketch2sim/optim/specification.py": "a67dd3b2f825790b05eefc2f0f71af82b3390cc7d8eef04fa1bef9250008f2ef",
}
# Haochen qualified the R6 and first-E1 registry readers separately against the
# same eight inputs, 24 other planning sources and complete Run 6 plan digest.
PUBLISHED_REGISTRY_READER = (
    "sketch2sim/optim/hysys/com_facts.py",
    "6ba3d37c80b7b0dcf922489eed8c572d6a434d57fa86289658ffcc6c6783be8f",
)
FIRST_E1_REGISTRY_READER = (
    PUBLISHED_REGISTRY_READER[0],
    "587547cf091b30dac6f75a3d733f30e7f67872500756f8d148137ea405ade663",
)
# Each mapping describes one complete edition relative to PLANNER_RELEASE.
# X117 qualified the two study settings files together with the first-E1 reader.
QUALIFIED_PLANNER_OVERRIDES = (
    {},
    dict([PUBLISHED_REGISTRY_READER]),
    dict([FIRST_E1_REGISTRY_READER]),
    {
        FIRST_E1_REGISTRY_READER[0]: FIRST_E1_REGISTRY_READER[1],
        "sketch2sim/optim/settings/capex_inputs.py": "3fddd4fc37a3513b6a8d55b72317e9ee770120f493ab6f83097f67e6146906b7",
        "sketch2sim/optim/settings/catalogue.py": "1ac6d005f3d223813c35ec31d891148ee08865b4873debd4bae4efdb76c61eaf",
    },
)
PLANNER_LIBRARIES = {
    "pydantic": "2.14.3",
    "pydantic-core": "2.50.4",
    "openpyxl": "3.1.5",
}
REGISTERED = re.compile(r"x2_run6_[0-9]{8}T[0-9]{9}")
OUTPUTS = (
    "d1_record.json",
    "gate_record.json",
    "match_report.json",
    "spec_manifest.json",
)


@dataclass(frozen=True)
class Run6Profile:
    d1_files: Mapping[str, Path]
    register: Path
    # Each entry retains both the path and the five-field fingerprint checked in the audit.
    files: Mapping[Path, Mapping]
    base_identity: Mapping
    plan_digest: str


@dataclass(frozen=True)
class Run6StandinCustody:
    """The test-only receipt boundary for the two public, fake-process M2 exercises."""

    run_id: str
    sha256: Mapping[str, str]
    input_paths: Mapping[str, Path]
    audit: Callable[[], Mapping]
    plan_digest: str


def same(left, right):
    return json.dumps(left, sort_keys=True, allow_nan=False) == json.dumps(
        right, sort_keys=True, allow_nan=False
    )


def plan_sha256(plan):
    """Hash every typed D1Plan field. Map and set order carry no meaning."""

    def wire(value):
        return json.dumps(
            value, ensure_ascii=True, separators=(",", ":"), allow_nan=False
        )

    def typed(value):
        kind = type(value)
        label = kind.__module__ + "." + kind.__qualname__
        if is_dataclass(value) and not isinstance(value, type):
            payload = [[f.name, typed(getattr(value, f.name))] for f in fields(value)]
        elif isinstance(value, BaseModel):
            payload = [
                [[k, typed(getattr(value, k))] for k in kind.model_fields],
                typed(value.model_fields_set),
                typed(value.model_extra),
                typed(getattr(value, "__pydantic_private__", None)),
            ]
        elif isinstance(value, Mapping):
            pairs = [[typed(k), typed(v)] for k, v in value.items()]
            payload = sorted(pairs, key=lambda pair: wire(pair[0]))
        elif isinstance(value, tuple | list):
            payload = [typed(item) for item in value]
        elif isinstance(value, set | frozenset):
            payload = sorted((typed(item) for item in value), key=wire)
        elif kind is float:
            require(math.isfinite(value), "Non-finite number in the Run 6 D1Plan")
            payload = value.hex()
        elif kind in (type(None), str, bool, int):
            payload = value
        else:
            raise MissingSource(f"Unqualified field type in the Run 6 D1Plan: {label}")
        return [label, payload]

    return hashlib.sha256(wire(typed(plan)).encode("ascii")).hexdigest()


def identity(stream):
    digest, size = signature(stream)
    st = os.fstat(stream.fileno())
    return dict(
        device=st.st_dev,
        file_id=st.st_ino,
        size=size,
        mtime_ns=st.st_mtime_ns,
        sha256=digest,
    )


def check_paths(profile, d1_files, locks):
    require(
        dict(d1_files) == dict(profile.d1_files),
        "Run 6 D1 input paths differ from the registered paths",
    )
    require(
        all(path in profile.files for path in d1_files.values()),
        "Run 6 D1 input is missing its registered fingerprint",
    )
    require(
        platform.python_version() == "3.13.17"
        and all(
            version(name) == expected for name, expected in PLANNER_LIBRARIES.items()
        ),
        "Run 6 historical acceptance is retained; the M2 planning runtime is unqualified",
    )
    editions = QUALIFIED_PLANNER_OVERRIDES
    for name, expected in PLANNER_RELEASE.items():
        source = locks.enter_context(stable_reader(ROOT / name))
        observed = signature(source)[0]
        editions = tuple(
            edition for edition in editions if edition.get(name, expected) == observed
        )
        require(
            editions,
            f"Run 6 historical acceptance is retained; unqualified M2 planning source: {name}",
        )
    for path, registered in profile.files.items():
        stream = locks.enter_context(stable_reader(path))
        require(
            same(identity(stream), dict(registered)),
            f"Run 6 registered file changed: {path.name}",
        )


def _audit(interpreter):
    # The released auditor installs the five archived scientific modules under their
    # original names. Isolate its module cache from the imports used for the M2 study.
    result = subprocess.run(
        [str(interpreter), "-I", "-B", "-X", "utf8", str(HOST), "--audit"],
        cwd=ROOT,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        check=False,
    )
    require(result.returncode == 0, "Run 6 historical owner audit refused the evidence")
    return json.loads(result.stdout.decode("utf-8"))


def _native_inputs(locks):
    host_stream = locks.enter_context(stable_reader(HOST))
    require(
        signature(host_stream)[0] == HOST_SHA,
        "Run 6 host source differs from its release",
    )
    # Inert declaration load only. The executable entry point runs solely with --audit
    # in a fresh interpreter after the parent has obtained the consumer's file holds.
    host_stream.seek(0)
    release = {"__name__": "_m2_readonly_run6_release", "__file__": str(HOST)}
    exec(compile(host_stream.read(), str(HOST), "exec"), release)
    for path, expected in release["INTERPRETER_PINS"].items():
        stream = locks.enter_context(stable_reader(path))
        require(
            signature(stream)[0] == expected,
            "Run 6 audit runtime differs from its release",
        )
    paths = {
        key: path
        for key, (path, _) in release["MATERIALS"].items()
        if key in {*D1_ROLES.values(), "register"}
    }
    return paths, lambda: _audit(release["INTERPRETER"])


def _load(stream):
    stream.seek(0)
    return json.load(stream)


@dataclass(frozen=True)
class _FirstE1Registration:
    program: Path
    batch_pattern: str
    claim: Path
    reservation: Path
    attempt: str | None


def first_e1_owner():
    """Select the fixed evidence locations belonging to the executing first-E1 host."""
    host = sys.modules.get("hysys_owner_first_e1_host")
    require(
        type(host) is ModuleType and host is sys.modules.get("__main__"),
        "the registered first-E1 host is required",
    )
    program = Path(getattr(host, "__file__", None) or "")
    if program == FIRST_E1_HOST:
        return host, _FirstE1Registration(
            FIRST_E1_HOST,
            r"x2_first_e1_[0-9]{8}T[0-9]{9}",
            HOST_LOGS / "x2_first_e1_attempt.json",
            ROOT / "runs/first_e1_host_run6/registration.json",
            None,
        )
    replacements = {
        ROOT / "tools/hysys_probes/hysys_owner_first_e1_attempt2.py": "attempt2",
        ROOT / "tools/hysys_probes/hysys_owner_first_e1_attempt3.py": "attempt3",
    }
    suffix = replacements.get(program)
    require(suffix is not None, "the registered first-E1 host is required")
    return host, _FirstE1Registration(
        program,
        f"x2_first_e1_{suffix}_" + r"[0-9]{8}T[0-9]{9}",
        HOST_LOGS / f"x2_first_e1_{suffix}_claim.json",
        ROOT / "runs" / f"first_e1_host_run6_{suffix}" / "registration.json",
        f"first-e1-run6-{suffix}",
    )


def _first_e1_handoff(context, receipt, locks):
    """Bind a witnessed auditor exit to the active worker or closeout supervisor."""
    host, registration = first_e1_owner()
    require(
        type(__loader__) is host.SourceLoader
        and type(context) is host._Context
        and context.phase in ("qualify", "closeout")
        and context.historical_receipt is receipt,
        "Run 6 material requires the registered first-E1 host and its observed receipt",
    )
    host.check_context(context, context.phase)
    claim = dict(context.registration)
    batch = context.batch
    require(
        "attempt" not in claim
        if registration.attempt is None
        else claim.get("attempt") == registration.attempt,
        "first-E1 attempt differs from its registered host",
    )
    require(
        batch.parent == HOST_LOGS
        and re.fullmatch(registration.batch_pattern, batch.name)
        and claim["log_dir"] == str(batch),
        "first-E1 audit handoff names another log",
    )

    def hold(path):
        return locks.enter_context(stable_reader(path))

    require(
        all(
            same(_load(hold(path)), claim)
            for path in (
                registration.claim,
                registration.reservation,
                batch / "registration.json",
            )
        )
        and host.verified_claim(
            claim, host.SCIENCE_PIN, signature(hold(registration.program))[0]
        )
        == batch,
        "the released host or single first-E1 registration differs",
    )
    # These two events predate E1 activation. The timeline, stdout and child exit
    # belong to the same first-E1 registration witnessed by the supervisor.
    preparation = host.checked_event(batch, "preparation", claim, context.guard)
    event = host.checked_event(batch, "historical", claim, context.guard)
    phase = host.phase_record(batch, "historical", claim, context.guard)
    stdout = hold(batch / "historical_stdout.txt").read()
    audited = host.validated_audit(host.strict(stdout))
    observed = event.get("observed_monotonic")
    require(
        type(event.get("actual_exit")) is int
        and event["actual_exit"] == 0
        and type(event.get("auditor_pid")) is int
        and event["auditor_pid"] > 0
        and event.get("r6_host_sha256") == HOST_SHA
        and event.get("stdout_sha256") == hashlib.sha256(stdout).hexdigest()
        and host.finite(observed)
        and phase["started"] <= observed < phase["end"]
        and same(audited, event["result"])
        and same(audited, receipt)
        and isinstance(preparation["immutable"], dict),
        "first-E1 historical Run 6 audit exit, timing or retained receipt differs",
    )
    return host, audited, preparation["immutable"]


def closed_first_e1_material(host_context, historical_receipt):
    """Read the original producer under an active first-E1 host's continuous custody."""
    return _closed_material(
        ROOT / "runs/m1_cs4",
        HOST_LOGS,
        first_e1=(host_context, historical_receipt),
    )


def closed_material(m1, hosts, *, standin=None, scratch=None):
    """Replay the registered standalone audit and hold its verified source material."""
    return _closed_material(m1, hosts, standin=standin, scratch=scratch)


@contextmanager
def _closed_material(m1, hosts, *, standin=None, scratch=None, first_e1=None):
    try:
        with ExitStack() as locks:
            if first_e1 is not None:
                require(
                    standin is None,
                    "first-E1 host cannot supply stand-in Run 6 material",
                )
                context, receipt = first_e1
                host, audit_result, held_before_audit = _first_e1_handoff(
                    context, receipt, locks
                )
            if standin is None:
                require(
                    m1 == ROOT / "runs/m1_cs4" and hosts == HOST_LOGS,
                    "native Run 6 admission is restricted to its fixed registration",
                )
                inputs, audit = _native_inputs(locks)
            else:
                require(
                    isinstance(standin, Run6StandinCustody)
                    and scratch is not None
                    and all(
                        safe(scratch) in safe(p).parents
                        for p in (m1, hosts, *standin.input_paths.values())
                    ),
                    "Run 6 stand-in evidence is outside the fake study",
                )
                inputs, audit = dict(standin.input_paths), standin.audit

            def hold(path):
                stream = locks.enter_context(stable_reader(path))
                if first_e1 is not None:
                    # Verify the identity held by the supervisor before it ran --audit
                    # and the identity still held by this process, not only the path.
                    original = held_before_audit.get(str(path))
                    require(
                        original is not None
                        and same(original, context.guard.records.get(str(path)))
                        and same(original, identity(stream)),
                        f"Run 6 file differs from first-E1 pre-audit custody: {path.name}",
                    )
                    stream.seek(0)
                return stream

            claim = _load(hold(hosts / "x2_run6_attempt.json"))
            rid = claim["d1_run_id"]
            uuid = claim["registration_uuid"]
            declared_batch = Path(claim["log_dir"])
            require(
                type(claim["run"]) is int
                and claim["run"] == 6
                and claim["profile"] == PROFILE
                and re.fullmatch(RUN_ID, rid)
                and re.fullmatch(UUID4, uuid)
                and claim["script_sha256"] == SCIENCE_SHA
                and claim["host_sha256"] == HOST_SHA
                and declared_batch.parent == hosts
                and REGISTERED.fullmatch(declared_batch.name),
                "wrong Run 6 producer or registration",
            )
            batch = safe(hosts / declared_batch.name)
            # Hold every record from which M2 consumes values, plus the terminal receipt
            # chain that authenticates them. The signed auditor checks all stage and
            # scientific evidence, including both independent P16 comparisons.
            terminal = (
                "verified_closeout.json",
                "closeout.json",
                "host_finish.json",
                "owner_exit.json",
                "publication_observation.json",
                "registration.json",
                "child_claim.json",
                "run6.jsonl",
                "consumed_sources.json",
            )
            for name in terminal:
                hold(batch / name)
            tokens = list(batch.glob("owner_commit_*"))
            require(len(tokens) == 1, "Run 6 closed owner publication must be unique")
            hold(tokens[0])
            prep = _load(hold(batch / "preflight.json"))
            measurement = _load(hold(batch / "measurement.json"))
            reports = {
                phase: hold(batch / f"{phase}_report.json")
                for phase in ("producer", "reopened")
            }
            directory = m1 / "d1" / rid
            docs = {name: hold(directory / name) for name in OUTPUTS}
            base = directory / "base.hsc"
            saved = identity(hold(base))
            reopened = identity(hold(m1 / "run6/persistence/reopen_check.hsc"))
            require(
                same(saved, measurement["saved_identity"])
                and same(reopened, measurement["reopen_identity"])
                and saved["size"] > 0
                and saved["sha256"] == reopened["sha256"]
                and (saved["device"], saved["file_id"])
                != (reopened["device"], reopened["file_id"]),
                "Run 6 saved producer base or independent reopened copy differs",
            )
            if standin is not None:
                require(
                    rid == standin.run_id
                    and saved["sha256"] == standin.sha256.get("base.hsc"),
                    "Run 6 stand-in custody differs from the registered producer",
                )

            require(
                set(inputs) == {*D1_ROLES.values(), "register"},
                "Run 6 M2 material roster differs",
            )
            bound = {}
            for key, path in inputs.items():
                measured = identity(hold(path))
                require(
                    same(prep["inputs"][key], {"path": str(path), **measured}),
                    f"Run 6 registered input differs: {key}",
                )
                bound[path] = measured
            archive = m1 / "run6/registered_sources"
            for name, source in {
                "planner": "specification",
                "executor": "specification_exec",
                "gate": "gate",
                "reactor": "reactor",
                "basis_check": "basis_check",
            }.items():
                path = archive / (source + ".py")
                fingerprint = identity(hold(path))
                require(
                    same(fingerprint, prep["source_copies"][name])
                    and fingerprint["sha256"] == prep["inputs"][name]["sha256"],
                    f"Run 6 registered source differs: {name}",
                )
                bound[path] = fingerprint

            result = audit() if first_e1 is None else audit_result
            require(
                result["verified"] is True
                and type(result["run"]) is int
                and result["run"] == 6
                and result["registration_uuid"] == uuid
                and Path(result["log_dir"]) == batch
                and type(result["child_exit"]) is int
                and result["child_exit"] == 0
                and result["accepted_base"] is True
                and same(
                    result["endpoints"], {"producer": "matched", "reopened": "matched"}
                ),
                "Run 6 requires verified exit zero and two matched endpoints",
            )
            require(
                type(measurement["exit_code"]) is int
                and measurement["exit_code"] == 0
                and measurement["registration_uuid"] == uuid
                and measurement["profile"] == PROFILE,
                "Run 6 measurement differs from the owner audit",
            )
            for name, stream in docs.items():
                require(
                    same(identity(stream), measurement["d1_outputs"][name]),
                    f"Run 6 closed D1 file differs: {name}",
                )
            for phase, stream in reports.items():
                require(
                    same(identity(stream), measurement["reports"][phase]["identity"]),
                    f"Run 6 closed endpoint file differs: {phase}",
                )
                endpoint = _load(stream)
                require(
                    endpoint["phase"] == phase
                    and endpoint["d1_run_id"] == rid
                    and endpoint["registration_uuid"] == uuid
                    and Path(endpoint["saved_case_path"]) == base
                    and endpoint["saved_case_sha256"] == saved["sha256"],
                    "Run 6 endpoint belongs to another saved case",
                )
            producer = _load(reports["producer"])
            record = _load(docs["d1_record.json"])
            match = _load(docs["match_report.json"])
            require(
                record["run_id"] == rid
                and same(match, producer["core"]["match_report"]),
                "Run 6 D1 record or comparison differs from its producer",
            )
            files = {role: inputs[key] for role, key in D1_ROLES.items()}
            material = dict(
                path=base,
                sha256=saved["sha256"],
                size=saved["size"],
                manifest=_load(docs["spec_manifest.json"]),
                record=record,
                match=match,
                inputs={k: item["sha256"] for k, item in prep["inputs"].items()},
                observed_voids=producer["core"]["void_fractions"],
                profile=Run6Profile(
                    MappingProxyType(dict(files)),
                    inputs["register"],
                    MappingProxyType(
                        {
                            path: MappingProxyType(dict(item))
                            for path, item in bound.items()
                        }
                    ),
                    MappingProxyType(dict(saved)),
                    standin.plan_digest if standin else REGISTERED_PLAN_SHA256,
                ),
            )
            if first_e1 is not None:
                host.check_context(context, context.phase)
            yield material
    except (
        AttributeError,
        IndexError,
        KeyError,
        OSError,
        TypeError,
        ValueError,
    ) as exc:
        if isinstance(exc, MissingSource):
            raise
        raise MissingSource(
            f"Run 6 accepted-base evidence is missing or malformed: {exc}"
        ) from exc
