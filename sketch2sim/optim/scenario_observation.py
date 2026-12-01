"""Capture one W9 observation on a separately owned session and in an exclusive attempt.

Importing this module creates no session. The caller supplies the reviewed source
pins, physical/economic inputs and an already running, otherwise idle session.
W9 never starts a session, writes a nominal case or borrows the nominal ledger.
An output control digest is an observation for the host's independent inventory.
"""

from __future__ import annotations

import hashlib
import json
import os
import threading
import time
from collections.abc import Mapping
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from uuid import UUID

from . import completion_exec as d0
from . import completion_run, metrics_engine, recovery
from . import evaluator as e1
from . import scenario_evidence as evidence
from . import spec_manifest as manifests
from . import specification as d1
from . import specification_exec as executor
from .design_basis import parse_design_basis
from .hysys.processes import census
from .m2_invocation import (
    atomic_copy,
    checked_bytes,
    require,
    safe,
    signature,
    stable_reader,
)
from .metrics_engine import MetricsEngine, plan_from_manifest
from .run_folder import RunFolder
from .settings.loader import canonical_json
from .variables import parse_variables

PROCEDURE_VERSION = evidence.W9_PROCEDURE_VERSION
_WORKSPACE_ROOT = Path(__file__).resolve().parents[2]
_UNCERTAIN_HOSTS = set()
_CONTROL = "w9_controls.json"
_OBSERVATION = "w9_observation.json"
_PROTECTED = {
    ".env",
    "probe11_cs4_oracle.hsc",
    "probe16_cs4_oracle.hsc",
    "probe11_cs4_oracle.json",
    "probe16_cs4_oracle.json",
}


def _sha(value):
    return hashlib.sha256(canonical_json(value)).hexdigest()


def _plain(value):
    if isinstance(value, Mapping):
        return {k: _plain(v) for k, v in value.items()}
    if isinstance(value, (tuple, list)):
        return [_plain(v) for v in value]
    return value


def _regular(path):
    path = safe(Path(path))
    require(
        path.name.casefold() not in _PROTECTED
        and path.is_file()
        and path.stat().st_nlink == 1,
        "invalid W9 source file",
    )
    return path


@dataclass(frozen=True)
class PinnedFile:
    path: Path
    sha256: str

    def read_json(self):
        return json.loads(checked_bytes(_regular(self.path), self.sha256))

    def verify(self):
        with stable_reader(_regular(self.path)) as handle:
            digest, size = signature(handle)
        require(digest == self.sha256 and size > 0, "pinned W9 file changed or empty")
        return size

    def copy_to(self, destination):
        require(
            Path(self.path).suffix.casefold() == Path(destination).suffix.casefold()
            and Path(destination).suffix.casefold() in (".hsc", ".json"),
            "only designated physical case or IR sources can be copied",
        )
        size = self.verify()
        atomic_copy(_CopySource(_regular(self.path), self.sha256, size), destination)
        return PinnedFile(destination, self.sha256)


@dataclass(frozen=True)
class _CopySource:
    path: Path
    sha256: str
    size: int


@dataclass(frozen=True)
class NominalBase:
    """Original D1 record, closed base bytes and the base store's subject binding."""

    record: PinnedFile
    case: PinnedFile
    base_case_id: str
    run_id: str
    manifest_sha256: str

    @classmethod
    def from_accepted(cls, accepted, binding, record):
        """Use the M2 acceptance and base-store identity already authenticated by their owners."""
        require(
            accepted.record == record.read_json()
            and accepted.sha256 == binding.base_sha256
            and accepted.record["run_id"] == binding.d1_run_id
            and accepted.manifest["manifest_sha256"] == binding.manifest_sha256,
            "the accepted D1 record and independent base store binding disagree",
        )
        original = PinnedFile(accepted.path, binding.base_sha256)
        require(
            original.verify() == accepted.size, "the accepted nominal base file differs"
        )
        return cls(
            record,
            original,
            binding.base_case_id,
            binding.d1_run_id,
            binding.manifest_sha256,
        )

    def inputs(self, subject):
        record = self.record.read_json()
        require(
            self.base_case_id == subject.verify_row["base_case_id"]
            and self.manifest_sha256 == subject.verify_row["manifest_sha256"]
            and self.run_id == record["run_id"]
            and record["outcome"]["status"] == "ok"
            and record["inputs"]["manifest_sha256"] == self.manifest_sha256
            and safe(Path(record["base_case"]["path"])) == safe(self.case.path)
            and record["base_case"]["size"] == self.case.verify()
            and record["d0_run_id"] == record["inputs"]["d0_run_id"],
            "the subject's original D1 record, closed base and store binding disagree",
        )
        return record["inputs"]


@dataclass(frozen=True)
class Subject:
    """Actual delivered point and reporting row, and the scientific inputs it used."""

    search_id: str
    point: dict
    verify_row: dict
    case: PinnedFile
    register: dict
    variant_key: str
    manifest: dict
    variables: dict
    settings: dict
    search: dict
    calibration_rows: list
    uncertainty_basis: dict
    calibration_c0: dict | None = None
    nominal_base: NominalBase | None = None
    modelling_register: PinnedFile | None = None

    def register_pin(self):
        if not metrics_engine.full_study_selected(self.settings):
            return None
        source = self.modelling_register
        require(
            isinstance(source, PinnedFile)
            and source.sha256
            == (self.verify_row.get("e2_breakdown") or {}).get(
                "modelling_register_sha256"
            )
            and _sha(source.read_json()) == _sha(self.register),
            "the full-study modelling register differs from the producing E1 row or the selected register",
        )
        return source.sha256

    def variant(self):
        matches = [
            v
            for v in evidence.scenario_variants(self.register)
            if v["key"] == self.variant_key
        ]
        require(
            len(matches) == 1 and matches[0]["recognized"],
            "unknown or unsupported registered alternative",
        )
        return matches[0]

    def binding(self):
        self.case.verify()
        verified = evidence._verified_source(
            self.point, self.verify_row, self.case.sha256
        )
        require(
            manifests.manifest_sha256(self.manifest) == verified["manifest_sha256"],
            "wrong nominal manifest",
        )
        require(
            self.settings["sha256"] == verified["settings_sha256"],
            "wrong producing settings",
        )
        evidence._native_identity(
            self.search,
            parse_variables(self.variables),
            self.settings,
            self.verify_row,
            self.search_id,
        )
        return {
            "search_id": self.search_id,
            "variant_key": self.variant_key,
            "register_sha256": self.variant()["register_sha256"],
            **{
                key: verified[key]
                for key in (
                    "eval_id",
                    "verify_id",
                    "run_id",
                    "base_case_id",
                    "case_sha256",
                    "verify_row_sha256",
                    "manifest_sha256",
                    "settings_sha256",
                    "evaluator_inputs_sha256",
                )
            },
        }


@dataclass(frozen=True)
class PhysicalInputs:
    """Answered E1 and E2 inputs used by the nominal project, independent of the variant."""

    search_settings: Mapping
    reporting_settings: Mapping
    bed_areas_m2: Mapping
    reference_flows_kgmole_h: Mapping
    bed_void_fractions: Mapping
    feeds: Mapping
    credited_streams: tuple | None
    product: tuple[str, str]

    def record(self):
        values = asdict(self)
        for key in ("search_settings", "reporting_settings"):
            values[key] = e1._set_rows(values[key])
        return values


@dataclass(frozen=True)
class PreparedBuild:
    """Independently inventoried D0 files and the originating nominal D1 input record."""

    nominal_record: PinnedFile
    nominal_d1_inputs: dict
    nominal_design_basis: dict
    record: PinnedFile
    completed: PinnedFile
    registry: object
    utilities: Mapping
    nominal_completed: PinnedFile
    completion_observation: PinnedFile | None = None

    def sources(self):
        return {
            "nominal_d0_record": self.nominal_record.sha256,
            "nominal_completed": self.nominal_completed.sha256,
            "completion_observation": self.completion_observation.sha256
            if self.completion_observation
            else None,
            "nominal_d1_inputs": _sha(self.nominal_d1_inputs),
            "nominal_design_basis": _sha(self.nominal_design_basis),
            "d0_record": self.record.sha256,
            "completed": self.completed.sha256,
            "registry": d1._registry_sha256(self.registry),
            "utilities": _sha(self.utilities),
        }


def _variant_inputs(subject, design_basis):
    variant = subject.variant()
    manifest = deepcopy(subject.manifest)
    basis = deepcopy(design_basis)
    variables = deepcopy(subject.variables)
    key, choice = variant["entry_id"], variant["choice"]
    units = manifest["units"]
    if key == evidence._SEGMENTS:
        count = {"40 segments per bed": 40, "80 segments per bed": 80}[choice]
        beds = units["R-101"]["beds"]
        require(
            len(beds) == len({b["hysys_name"] for b in beds}) == 2,
            "two independently identified beds required",
        )
        for bed in beds:
            bed["specs"]["segments"]["value"] = count
    elif key == evidence._STAGES:
        count, feed = evidence._STAGE_FEEDS[choice]
        units["T-101"]["stages"]["value"] = count
        units["T-101"]["feed_stage"]["value"] = feed
        for setting in variables["structural_tier"]:
            if setting["id"] == units["T-101"]["stages"]["variable_id"]:
                setting["initial"] = count
    elif key == evidence._PRESSURE:
        slot = units["V-103"]["specs"]["VesselPressureDrop"]
        require(
            slot["value"] == 2110 and slot["unit"] == "kPa",
            "wrong nominal flash source",
        )
        slot["value"] = 2090
    elif key == evidence._PACKAGE:
        prop = manifest["completion"]["property_package"]
        require(
            prop["to"] == basis["property_package"]["name"] == "SRK"
            and prop["fluid_package"] == "Basis-1",
            "wrong nominal property package",
        )
        prop["to"] = basis["property_package"]["name"] = choice
    elif key == evidence._CLOSURE:
        original = ["close:RCY-1", "close:RCY-2"]
        seq = manifest["solve_order"]
        require(
            [s for s in seq if s.startswith("close:")] == original,
            "wrong nominal recycle procedure",
        )
        if choice == "RCY-2 first":
            a, b = (seq.index(s) for s in original)
            seq[a], seq[b] = seq[b], seq[a]
        else:
            require(choice == "both together", "unsupported recycle procedure")
    else:
        raise ValueError(evidence._absent(variant))
    manifest["manifest_sha256"] = manifests.manifest_sha256(manifest)
    return manifest, parse_design_basis(basis), parse_variables(variables)


def _nominal_inputs(subject, nominal):
    require(
        isinstance(subject.nominal_base, NominalBase),
        "original subject-bound D1 base is required",
    )
    origin = subject.nominal_base.inputs(subject)
    require(
        origin["d0_record_sha256"] == _sha(nominal)
        and origin["completed_case_sha256"] == nominal["completed_case"]["sha256"],
        "the supplied D0 fork does not belong to the subject's original D1 base",
    )
    return origin


def _check_timeouts(values):
    require(
        all(
            evidence._finite(value) and 0 < value <= threading.TIMEOUT_MAX
            for value in values
        ),
        "a W9 deadline is outside the installed timer's finite range",
    )


def observation_intent(subject, *, build=None, physical=None, timeouts=None):
    """Exact pre-run content that an external authority can independently pin."""
    source = {"verified_case": subject.case.sha256}
    modelling_register = subject.register_pin()
    if modelling_register is not None:
        source["modelling_register"] = modelling_register
    if timeouts is not None:
        _check_timeouts(timeouts.record().values())
    if build is not None:
        require(
            build.nominal_d1_inputs
            == _nominal_inputs(subject, build.nominal_record.read_json()),
            "the rebuilt input record differs from the original D1 base",
        )
        source.update(
            build.sources(),
            nominal_d1_record=subject.nominal_base.record.sha256,
            nominal_base=subject.nominal_base.case.sha256,
        )
    return {
        "procedure_version": PROCEDURE_VERSION,
        "subject": subject.binding(),
        "source_pins": source,
        "physical_inputs_sha256": _sha(physical.record()) if physical else None,
        "d1_timeouts": timeouts.record() if timeouts else None,
        "first_native_contexts": (
            [
                "E-103.ProductStream.name on the paid/cold W9 case",
                "V-103.VesselPressureDrop.GetValue(kPa) on the free paid/cold W9 case",
            ]
            if build is not None
            else ["E-103.ProductStream.name on the cold W9 tray-count case"]
        ),
        "scientific_inputs_sha256": _sha(
            {
                "manifest": subject.manifest,
                "variables": subject.variables,
                "settings": subject.settings,
                "search": subject.search,
                "calibration": subject.calibration_rows,
                "calibration_c0": subject.calibration_c0,
                "uncertainty_basis": subject.uncertainty_basis,
            }
        ),
        "source_code": {
            name: evidence._source_pin(name)
            for name in (
                "scenario_observation.py",
                "scenario_evidence.py",
                "evaluator.py",
                "completion_exec.py",
                "completion_run.py",
                "specification.py",
                "specification_exec.py",
                "metrics_engine.py",
                "m2_driver.py",
                "m2_invocation.py",
                "recovery.py",
                "spec_manifest.py",
                "gate.py",
                "variables.py",
                "constraints.py",
            )
        },
    }


def _release(authority, intent, workspace):
    control = authority.read_json()
    uid = control.get("attempt_id")
    require(
        isinstance(uid, str)
        and str(UUID(uid)) == uid
        and uid != intent["subject"]["run_id"],
        "invalid isolated attempt UUID",
    )
    root = safe(Path(workspace))
    require(
        root.is_relative_to(_WORKSPACE_ROOT)
        and root.is_dir()
        and str(root) == control.get("workspace"),
        "wrong or absent isolated workspace",
    )
    require(
        control.get("intent_sha256") == _sha(intent)
        and isinstance(control.get("authority_ref"), str)
        and control["authority_ref"].strip(),
        "independent W9 release does not cover these inputs",
    )
    folder = safe(root / uid)
    folder.mkdir(exist_ok=False)
    _write_once(
        folder / "w9_attempt.json",
        canonical_json(
            {
                "evidence_version": 2,
                "authority_sha256": authority.sha256,
                "control": control,
                "intent": intent,
            }
        ),
    )
    return control, folder


def _borrow_token(session):
    require(
        session.app is not None
        and session.case is None
        and session.own_pid is not None,
        "a separately owned running session with no open case is required",
    )
    token = (session.own_pid, session.own_started)
    now = census(session.processes)
    require(
        all(type(item) is int and item > 0 for item in token)
        and now.error is None
        and now.running == {token[0]}
        and not now.unreadable
        and now.started.get(token[0]) == token[1],
        "borrowed W9 session has no verified live PID and start time",
    )
    require(
        token not in _UNCERTAIN_HOSTS,
        "borrowed W9 session is quarantined after an uncertain case operation",
    )
    _check_timeouts((session.open_timeout_s,))
    return token


class _IsolatedSession:
    """G1 is lent by the host. Only pinned attempt files can be opened; no implicit launch."""

    def __init__(self, session, folder, audit):
        token = _borrow_token(session)
        self.host = session
        self.token = token
        self.folder = folder
        self.pinned = {}
        self.audit = audit
        self.opens = []

    def __getattr__(self, key):
        return getattr(self.host, key)

    def allow(self, path, digest):
        path = safe(Path(path))
        require(
            path.is_relative_to(self.folder) and evidence._pin(digest),
            "nonlocal isolated input",
        )
        self.pinned[path] = digest

    def open(self, path):
        require(
            self.token not in _UNCERTAIN_HOSTS,
            "uncertain host cannot open another case",
        )
        path = safe(Path(path))
        require(path in self.pinned, "unregistered isolated case open")
        with stable_reader(path) as stream:
            digest, size = signature(stream)
            require(
                size and digest == self.pinned[path],
                "isolated case changed before Open",
            )
            try:
                result = self.host.open(path)
                require(
                    self.host.case_path == path and self.host.case is not None,
                    "Open did not activate the pinned case",
                )
            except BaseException:
                # G1 publishes a handle only after Activate returns. An exception
                # cannot prove that the host has no open case.
                _UNCERTAIN_HOSTS.add(self.token)
                raise
            entry = {"path": path.relative_to(self.folder).as_posix(), "sha256": digest}
            self.opens.append(entry)
            self.audit("open", entry)
            return result

    def deadline(self, seconds):
        _check_timeouts([seconds])
        return self.host.deadline(seconds)

    def close(self):
        require(
            self.token not in _UNCERTAIN_HOSTS,
            "the host must recover the uncertain case",
        )
        try:
            return self.host.close()
        except BaseException:
            _UNCERTAIN_HOSTS.add(self.token)
            raise

    def save_as(self, path):
        path = safe(Path(path))
        require(
            path.is_relative_to(self.folder) and not path.exists(),
            "invalid isolated SaveAs destination",
        )
        result = self.host.save_as(path)
        self.audit("save", {"path": path.relative_to(self.folder).as_posix()})
        return result

    def restart(self):
        raise e1.SessionError(
            "the lent W9 session ended; a new native start requires its own host authority"
        )


def _write_once(path, data):
    evidence._publish_immutable(safe(path), data)


def repair_publication(root, *, terminal_sha256):
    """Complete publication only from a separately pinned terminal. Never repeat plant work."""
    folder = safe(Path(root))
    require(
        folder.is_relative_to(_WORKSPACE_ROOT)
        and str(UUID(folder.name)) == folder.name,
        "publication repair requires the released local W9 attempt",
    )
    declaration = json.loads(_regular(folder / "w9_attempt.json").read_bytes())
    receipt = PinnedFile(folder / "w9_terminal.json", terminal_sha256).read_json()
    require(
        receipt["evidence_version"] == 2 and receipt["attempt_id"] == folder.name,
        "unrelated W9 terminal",
    )
    observation = canonical_json(receipt["observation"])
    controls = receipt["controls"]
    require(
        controls["observation_sha256"] == hashlib.sha256(observation).hexdigest()
        and controls["attempt_id"]
        == declaration["control"]["attempt_id"]
        == folder.name
        and controls["authority_sha256"] == declaration["authority_sha256"]
        and controls["intent_sha256"]
        == declaration["control"]["intent_sha256"]
        == _sha(declaration["intent"])
        and controls["subject"]
        == receipt["observation"]["subject"]
        == declaration["intent"]["subject"],
        "terminal controls do not bind their observation",
    )
    for name, data in (
        (_OBSERVATION, observation),
        (_CONTROL, canonical_json(controls)),
    ):
        path = safe(folder / name)
        if path.exists():
            require(
                checked_bytes(path, hashlib.sha256(data).hexdigest()) == data,
                "a conflicting publication already exists",
            )
        else:
            _write_once(path, data)
    return {
        "root": folder,
        "observed_controls_sha256": _sha(controls),
        "terminal_sha256": terminal_sha256,
    }


def _publish(folder, kind, binding, ctrl, observation):
    ob = {"kind": kind, "subject": binding, **observation}
    ob_bytes = canonical_json(ob)
    controls = {
        "kind": kind,
        "evidence_version": 2,
        "attempt_id": folder.name,
        "subject": binding,
        "observation_sha256": hashlib.sha256(ob_bytes).hexdigest(),
        **ctrl,
    }
    terminal = canonical_json(
        {
            "evidence_version": 2,
            "attempt_id": folder.name,
            "controls": controls,
            "observation": ob,
        }
    )
    _write_once(folder / "w9_terminal.json", terminal)
    return repair_publication(
        folder, terminal_sha256=hashlib.sha256(terminal).hexdigest()
    )


def _read_member(run, target, member, how, use, expect=None):
    problems = []
    run.check(
        d1.Check(target, member, how, use, expect, record_only=expect is None), problems
    )
    require(not problems, "; ".join(problems))
    return run.reads[(target.item or target.name, member)]


def _new_run(session, plan, timeouts, log, folder, clock, sleep):
    return executor._Run(
        session, plan, timeouts, log, sleep, clock, executor.QUIESCENCE_POLL_S, folder
    )


def _close_if_open(session, seconds):
    if session.case is not None and session.app is not None:
        with session.deadline(seconds):
            session.close()


def observe_verified_trays(
    *,
    subject,
    plan,
    session,
    authority,
    workspace,
    timeouts,
    clock=time.monotonic,
    sleep=time.sleep,
):
    """Read the tray count in the delivered case without solving or opening the original."""
    began = clock()
    require(
        isinstance(timeouts, d1.D1Timeouts), "all tray-read block deadlines required"
    )
    variant = subject.variant()
    require(
        variant["entry_id"] == evidence._TRAYS
        and plan.manifest_sha256 == manifests.manifest_sha256(subject.manifest),
        "tray request and plan do not identify this verified column",
    )
    intent = observation_intent(subject, timeouts=timeouts)
    _borrow_token(session)
    control, folder = _release(authority, intent, workspace)
    events = []

    def log(kind, values):
        events.append([kind, values])

    isolated = _IsolatedSession(session, folder, log)
    copy = subject.case.copy_to(folder / "verified_copy.hsc")
    isolated.allow(copy.path, copy.sha256)
    run = _new_run(isolated, plan, timeouts, log, folder, clock, sleep)
    name = subject.manifest["units"]["T-101"]["hysys_name"]
    require(
        name == plan.column, "the D1 column differs from the declared physical source"
    )
    try:
        with isolated.deadline(timeouts.read_s):
            isolated.open(copy.path)
            column = _column_physics(run, subject.manifest, "verified tray recost")
    finally:
        _close_if_open(isolated, timeouts.read_s)
    copy.verify()
    study = {}
    if metrics_engine.full_study_selected(subject.settings):
        binding = metrics_engine._costing_binding(
            subject.manifest,
            plan,
            full_study=True,
            modelling_register_sha256=subject.register_pin(),
        )
        study["full_study_costing_binding"] = asdict(binding)
    return _publish(
        folder,
        "verified_tray_read",
        intent["subject"],
        {
            "authority_ref": control["authority_ref"],
            "intent_sha256": control["intent_sha256"],
            "checkpoints": {"nominal": copy.sha256},
            "authority_sha256": authority.sha256,
            "producer": "sketch2sim.optim.specification_exec._Run.check",
            "producer_sha256": evidence._source_pin("specification_exec.py"),
            "column_hysys_name": name,
            "nominal_manifest": subject.manifest,
            **study,
        },
        {
            "observed_case_sha256": copy.sha256,
            "access": "tray_section.NumberOfTrays.get",
            "column_id": "T-101",
            "tray_section": executor.TRAY_SECTION,
            "column_readback": column,
            "observation_wall_s": _wall_read(clock() - began, []),
            "objects": run.objects,
            "events": events,
        },
    )


def _ledger_bytes(search):
    with stable_reader(_regular(search / e1.LEDGER_NAME)) as stream:
        return stream.read()


def _inventory_files(root, ctrl):
    common = {"w9_attempt.json", "w9_terminal.json"}
    if ctrl["kind"] == "verified_tray_read":
        return common | {"verified_copy.hsc"}
    require(ctrl["kind"] == "isolated_native", "unsupported W9 inventory")
    names = {
        "nominal_verified_copy.hsc",
        "completed_copy.hsc",
        "candidate_open.hsc",
        "scenario_base.hsc",
        "observation.jsonl",
        f"isolated_search/{e1.LEDGER_NAME}",
    }
    for path in (root / "isolated_search" / e1.VERIFIED_DIR).glob("*.hsc"):
        require(path.stem.isdecimal(), "invalid isolated verification filename")
        names.add(path.relative_to(root).as_posix())
    return common | {name for name in names if safe(root / name).is_file()}


def _check_authority(root, authority, attempt_sha256):
    attempt = PinnedFile(root / "w9_attempt.json", attempt_sha256).read_json()
    control = authority.read_json()
    require(
        attempt["evidence_version"] == 2
        and attempt["authority_sha256"] == authority.sha256
        and attempt["control"] == control
        and control["attempt_id"] == root.name
        and safe(Path(control["workspace"])) == root.parent
        and _sha(attempt["intent"]) == control["intent_sha256"],
        "W9 attempt differs from the independent pre-run authority",
    )
    return attempt


def inventory_observation(root, *, controls_sha256, checkpoints, inventory):
    """Authenticate actual attempt bytes against a separately supplied operator inventory."""
    root = safe(Path(root))
    require(
        isinstance(inventory, Mapping)
        and set(inventory)
        == {
            "authority_path",
            "authority_sha256",
            "intent_sha256",
            "observation_sha256",
            "files",
        },
        "independent W9 authority, observation and file inventory required",
    )
    authority = PinnedFile(
        Path(inventory["authority_path"]), inventory["authority_sha256"]
    )
    ctrl = PinnedFile(root / _CONTROL, controls_sha256).read_json()
    files = inventory["files"]
    require(
        isinstance(files, Mapping) and set(files) == _inventory_files(root, ctrl),
        "incomplete or extraneous independent W9 file inventory",
    )
    for name, digest in files.items():
        PinnedFile(root / name, digest).verify()
    attempt = _check_authority(root, authority, files["w9_attempt.json"])
    ob = PinnedFile(root / _OBSERVATION, inventory["observation_sha256"]).read_json()
    terminal = PinnedFile(
        root / "w9_terminal.json", files["w9_terminal.json"]
    ).read_json()
    require(
        ctrl["evidence_version"] == terminal["evidence_version"] == 2
        and ctrl["attempt_id"] == terminal["attempt_id"] == root.name
        and ctrl["authority_sha256"] == authority.sha256
        and ctrl["intent_sha256"]
        == attempt["control"]["intent_sha256"]
        == inventory["intent_sha256"]
        and ctrl["observation_sha256"] == inventory["observation_sha256"]
        and ctrl["subject"] == ob["subject"] == attempt["intent"]["subject"]
        and ctrl["kind"] == ob["kind"]
        and _sha(ctrl) == _sha(terminal["controls"])
        and _sha(ob) == _sha(terminal["observation"])
        and checkpoints == ctrl["checkpoints"],
        "independent W9 subjects, terminal or checkpoints differ",
    )
    require(
        "operation" not in attempt["intent"]
        and attempt["intent"].get("source_pins", {}).get("verified_case")
        == ctrl["subject"]["case_sha256"],
        "pre-run authority does not cover the observed case",
    )
    if ctrl["kind"] == "verified_tray_read":
        require(
            checkpoints == {"nominal": files["verified_copy.hsc"]}
            and checkpoints["nominal"] == ctrl["subject"]["case_sha256"],
            "wrong independent verified-tray checkpoint",
        )
    else:
        paths = ctrl["checkpoint_files"]
        require(
            set(paths) == set(checkpoints)
            and all(files[path] == checkpoints[key] for key, path in paths.items()),
            "isolated checkpoint files differ",
        )
        for key, name in (
            ("open", "candidate_open.hsc"),
            ("closed_base", "scenario_base.hsc"),
        ):
            require(
                (key in paths) == (name in files) and paths.get(key, name) == name,
                "wrong isolated checkpoint path",
            )
        reportfiles = [
            s for s in files if s.startswith("isolated_search/" + e1.VERIFIED_DIR + "/")
        ]
        if "reporting" in paths:
            require(
                paths["reporting"] in reportfiles, "missing isolated reporting save"
            )
        if "row" in ob:
            require(
                reportfiles == [paths["reporting"]], "wrong isolated reporting save"
            )
        require(
            files["observation.jsonl"] == ob["run_log_sha256"],
            "changed isolated process log",
        )
        if "nominal_verified_copy.hsc" in files:
            require(
                files["nominal_verified_copy.hsc"] == ctrl["subject"]["case_sha256"],
                "wrong verified nominal case",
            )
        if "completed_copy.hsc" in files:
            require(
                files["completed_copy.hsc"]
                == attempt["intent"]["source_pins"]["completed"],
                "wrong D0 output copy",
            )
        ledger = "isolated_search/" + e1.LEDGER_NAME
        require(
            ctrl.get("ledger_sha256") == files.get(ledger), "changed isolated ledger"
        )
        rows = _log_records(root / ledger) if ledger in files else []
        paid = _paid_work(_log_records(root / "observation.jsonl"), rows)
        require(
            all(_sha(ob["accounting"].get(k)) == _sha(v) for k, v in paid.items()),
            "isolated charged work differs from the ledger/log",
        )
        if "row" in ob:
            row = ob["row"]
            require(
                set(checkpoints) == {"open", "closed_base", "reporting"}
                and rows
                and rows[-1] == row
                and type(row.get("verifies")) is int
                and paths["reporting"]
                == f"isolated_search/{e1.VERIFIED_DIR}/{row['verifies']}.hsc"
                and any(
                    r["eval_id"] == row["verifies"]
                    and r["x"] == row["x"]
                    and e1.converged(r)
                    for r in rows[:-1]
                ),
                "isolated reporting row or local subject differs from the actual ledger",
            )
        else:
            require(
                isinstance(ob.get("procedural_stop"), dict),
                "missing terminal disposition of isolated work",
            )
    return {
        "root": root,
        "controls_sha256": controls_sha256,
        "checkpoints": dict(checkpoints),
        "inventory": deepcopy(dict(inventory)),
    }


def inspect_incomplete_attempt(
    root, *, authority, attempt_sha256, log_sha256, ledger_sha256
):
    """Read already charged work after a lost terminal. Nothing here can publish results or open a case."""
    root = safe(Path(root))
    attempt = _check_authority(root, authority, attempt_sha256)
    require(
        not (root / "w9_terminal.json").exists(),
        "use the existing terminal to repair publication",
    )
    d0_attempt = attempt["intent"].get("operation") == "independent W9 D0 completion"
    log = root / ("d0_observation.jsonl" if d0_attempt else "observation.jsonl")
    ledger = root / "isolated_search" / e1.LEDGER_NAME
    for path, pin in ((log, log_sha256), (ledger, ledger_sha256)):
        require(path.is_file() == (pin is not None), "partial work inventory differs")
        if pin is not None:
            PinnedFile(path, pin).verify()
    records = _log_records(log) if log_sha256 else []
    rows = _log_records(ledger) if ledger_sha256 else []
    blocks = [r["data"] for r in records if r["event"] == "w9.block"]
    return {
        "subject": attempt["intent"]["subject"],
        "disposition": "incomplete",
        "observation_wall_s": None,
        "d1_blocks": len(blocks),
        "d1_seconds": sum(r["seconds"] for r in blocks),
        **_paid_work(records, rows),
    }


def _build_sources(subject, build, effective, basis, physical, folder):
    nominal = build.nominal_record.read_json()
    selected = build.record.read_json()
    origin = build.nominal_d1_inputs
    require(
        origin.get("manifest_sha256") == manifests.manifest_sha256(subject.manifest)
        and origin.get("d0_record_sha256") == _sha(nominal)
        and origin.get("completed_case_sha256") == nominal["completed_case"]["sha256"]
        and origin.get("design_basis_sha256")
        == _sha(parse_design_basis(build.nominal_design_basis).model_dump(mode="json")),
        "nominal D1 evidence does not bind the model, D0 and basis",
    )
    left, right = nominal["inputs"]["hashes"], selected["inputs"]["hashes"]
    for key in ("case", "unit_view", "topology"):
        require(
            evidence._pin(left.get(key)) and left[key] == right.get(key),
            "foreign original fork case or IR",
        )
    require(
        nominal["inputs"]["d0_version"] == selected["inputs"]["d0_version"],
        "D0 producer differs",
    )
    variant = subject.variant()
    expected = deepcopy(nominal["inputs"]["arguments"])
    if variant["entry_id"] == evidence._STAGES:
        col = expected["columns"]["T-101"]
        col["stages"], col["feed_stage"] = evidence._STAGE_FEEDS[variant["choice"]]
    require(
        expected == selected["inputs"]["arguments"]
        and right["arguments"] == _sha(expected),
        "foreign D0 column or utility input",
    )
    expected_block = deepcopy(subject.manifest["completion"])
    if variant["entry_id"] == evidence._PACKAGE:
        expected_block["property_package"]["to"] = basis.property_package.name
    require(
        right["completion_block"] == completion_run.read_block(expected_block).sha256
        and left["completion_block"]
        == completion_run.read_block(subject.manifest["completion"]).sha256,
        "foreign D0 completion recipe",
    )
    require(
        selected["basis_change"]["package_after"] == basis.property_package.name
        and selected["basis_change"]["reaction_sets"] == []
        and selected["inputs"]["design_basis"]
        == {
            "components_required": list(basis.components.required),
            "property_package": basis.property_package.name,
        }
        and right["design_basis"] == _sha(selected["inputs"]["design_basis"]),
        "D0 did not establish the specified package on a build with no reaction set",
    )
    # The completed topology, physical connections and component order carry the
    # subject's source, even where a stage count or the package changes.
    for key in ("handle_table", "structure_operations", "component_order"):
        require(nominal[key] == selected[key], f"isolated D0 changed {key}")
    if build.completion_observation is not None:
        receipt = build.completion_observation.read_json()
        require(
            receipt["scope"] == "independent W9 D0 completion"
            and receipt["subject"] == subject.binding()
            and receipt["record_sha256"] == build.record.sha256
            and receipt["completed_sha256"] == build.completed.sha256
            and receipt["sources"]
            == {k: left[k] for k in ("case", "unit_view", "topology")}
            and _disk_sha(
                build.completion_observation.path.parent / "d0_observation.jsonl"
            )
            == receipt["log_sha256"]
            and (
                receipt["wall_s"] is None
                or evidence._finite(receipt["wall_s"])
                and receipt["wall_s"] >= 0
            ),
            "D0 timing or source provenance differs",
        )
        d0_account = {
            "scope": receipt["scope"],
            "wall_s": receipt["wall_s"],
            "receipt_sha256": build.completion_observation.sha256,
        }
    else:
        require(
            selected == nominal
            and build.completed.sha256 == build.nominal_completed.sha256,
            "a separate D0 completion needs its independently inventoried elapsed time and case evidence",
        )
        d0_account = {
            "scope": "previously paid nominal D0",
            "wall_s": 0.0,
            "receipt_sha256": None,
        }
    require(
        selected["completed_case"]["sha256"] == build.completed.sha256,
        "D0 does not own the supplied completed case",
    )
    copy = build.completed.copy_to(folder / "completed_copy.hsc")
    with stable_reader(copy.path):
        plan = d1.plan_d1(
            effective,
            selected,
            basis,
            product=physical.product,
            registry=build.registry,
            utilities=build.utilities,
            case_file=copy.path,
        )
    lineage = {
        "mode": "isolated_D0_D1_rebuild",
        "completion_accounting": d0_account,
        "nominal_case_sha256": subject.case.sha256,
        "nominal_d1_inputs": origin,
        "nominal_d0_record_sha256": _sha(nominal),
        "nominal_fork_inputs": {k: left[k] for k in ("case", "unit_view", "topology")},
        "isolated_fork_inputs": {
            k: right[k] for k in ("case", "unit_view", "topology")
        },
        "isolated_d0_record_sha256": _sha(selected),
        "isolated_completed_sha256": copy.sha256,
        "isolated_d1_inputs": _plain(plan.inputs),
    }
    require(
        build.nominal_completed.sha256 == origin["completed_case_sha256"],
        "nominal D0 output differs from the original D1 inputs",
    )
    build.nominal_completed.verify()
    with stable_reader(_regular(build.nominal_completed.path)):
        original_plan = d1.plan_d1(
            subject.manifest,
            nominal,
            parse_design_basis(build.nominal_design_basis),
            product=physical.product,
            registry=build.registry,
            utilities=build.utilities,
            case_file=build.nominal_completed.path,
        )
    return original_plan, plan, copy, lineage


@contextmanager
def _block(run, name, seconds):
    run.block = name
    run.block_seconds = seconds
    started = run.clock()
    try:
        with run.session.deadline(seconds):
            yield
    except BaseException as error:
        reason = (
            error.reason if isinstance(error, executor._ProtocolStop) else str(error)
        )
        result = executor._block_entry(run, started, f"stopped: {reason}")
        run.blocks.append(result)
        run.log("w9.block", result)
        raise
    else:
        result = executor._block_entry(run, started, "ok")
        run.blocks.append(result)
        run.log("w9.block", result)


def _execute_d1_block(run, block):
    with _block(run, block.name, getattr(run.timeouts, block.timeout)):
        problems = []
        for step in block.steps:
            run.run_step(step, problems)
        require(not problems, "; ".join(problems))


def _engine(
    physical, plan, effective_manifest, settings, *, modelling_register_sha256=None
):
    ep = plan_from_manifest(
        effective_manifest,
        product=plan.gate_inputs.product.component,
        components=plan.gate_inputs.component_order,
        molecular_weights=plan.gate_inputs.molecular_weights,
        feeds=physical.feeds,
        credited_streams=physical.credited_streams,
        cs4_d1_plan=plan if "capex_inputs" in settings else None,
        **(
            {"full_study": True, "modelling_register_sha256": modelling_register_sha256}
            if metrics_engine.full_study_selected(settings)
            else {}
        ),
    )
    engine = MetricsEngine(settings=settings, plan=ep)
    from .m2_driver import _science_reads

    reads, _ = _science_reads(engine, plan)
    return engine, reads, {s.key: s.utility for s in ep.energy_streams}


def _read_coordinate(ev, variable):
    handle = variable.hysys_handle
    member = e1._member(handle.member)
    obj = ev._resolve(handle)
    kind = ev._kinds[variable.id]
    if kind == "set_value":
        return getattr(obj, member).GetValue(variable.unit)
    if kind == "ratio_flow":
        return getattr(obj, member).GetValue("kgmole/h") / ev._flows[variable.id]
    if kind == "tee_split":
        return getattr(obj, member)[handle.index]
    if kind == "bed_length":
        return getattr(obj, member) * ev._areas[variable.id]
    return getattr(obj, member)


def _candidate(run, ev, x, variables):
    ev._checked_x(x)
    with _block(
        run, "apply verified candidate with recycles open", run.timeouts.writes_s
    ):
        run.hold()
        ev._check_beds()
        for variable in variables.variables:
            ev._write(variable, x[variable.id])
        observed = {v.id: _read_coordinate(ev, v) for v in variables.variables}
        require(
            all(d1.same_value(observed[k], v) for k, v in x.items()),
            "open candidate vector read-back differs",
        )
    return observed


def _save_closed_file(run, name):
    dest = safe(run.out / name)
    with _block(run, "save " + name, run.timeouts.save_s):
        run.session.save_as(dest)
    executor._wait_for_file(run, dest)
    _close_if_open(run.session, run.timeouts.read_s)
    with stable_reader(dest) as fh:
        sha, size = signature(fh)
    require(size > 0, "empty isolated saved case")
    run.session.allow(dest, sha)
    return dest, sha


def _recycle_state(run):
    state = {}
    for name in run.plan.recycles:
        op = run.operation(name)
        ignored = run.call(
            "recycle.IsIgnored.get", lambda op=op: op.IsIgnored, name=name
        )
        code = run.call(
            "recycle.RecycleConvergence.get",
            lambda op=op: op.RecycleConvergence,
            name=name,
        )
        require(
            type(ignored) is bool
            and evidence._finite(code)
            and int(code) == code
            and code in (0, 1, 2, 3),
            "unreadable or invalid raw recycle status",
        )
        state[name] = {"ignored": ignored, "code": int(code)}
    return state


def _same_reading(actual, expected):
    if isinstance(expected, Mapping):
        return (
            isinstance(actual, Mapping)
            and actual.keys() == expected.keys()
            and all(
                _same_reading(actual[key], value) for key, value in expected.items()
            )
        )
    if isinstance(expected, (list, tuple)):
        return (
            isinstance(actual, (list, tuple))
            and len(actual) == len(expected)
            and all(_same_reading(a, b) for a, b in zip(actual, expected, strict=True))
        )
    return d1.same_value(actual, expected)


def _record_mismatch(
    run,
    phase,
    group,
    stream,
    field,
    unit,
    expected,
    observed,
    *,
    expected_present=True,
    observed_present=True,
):
    """Keep the quantitative mismatch in both the journal and the stopped report."""
    known = evidence._finite(observed) and not e1.gate.is_sentinel(observed)
    difference = observed - expected if known and evidence._finite(expected) else None
    record = {
        "phase": phase,
        "group": group,
        "stream": stream,
        "field": field,
        "unit": unit,
        "expected": expected,
        "observed": observed if known else None,
        "observed_minus_expected": difference,
        "expected_present": expected_present,
        "observed_present": observed_present,
    }
    prior = "unknown" if expected is None else f"{expected} {unit}"
    current = f"{observed} {unit}" if known else "unknown"
    if not known and observed is not None:
        # Retain the native sentinel or a printable non-finite read in JSON.
        record["observed_raw"] = (
            observed if evidence._finite(observed) else str(observed)
        )
        current += f" (raw {observed})"
    run.log("w9.costing_mismatch", record)
    delta = "unavailable" if difference is None else f"{difference:+g} {unit}"
    return f"{stream} {field} expected {prior}, observed {current}, observed minus expected {delta}"


def _check_raw(run, phase, observed, expected, reason):
    if not isinstance(observed, Mapping) or not isinstance(expected, Mapping):
        raise ValueError(reason)
    full = "costing_reference" in expected or "costing_reference" in observed
    definitions = (
        metrics_engine.costing_read_members()
        if full
        else metrics_engine.COSTING_READ_MEMBERS
    )
    if _same_reading(observed, expected):
        if not full or evidence._same_costing_reads(observed, expected):
            return
    changes = []
    for group, (_, field, unit, _) in definitions.items():
        recorded = expected.get(group, {})
        measured = observed.get(group, {})
        if not isinstance(recorded, Mapping) or not isinstance(measured, Mapping):
            continue
        for stream in sorted(recorded.keys() | measured.keys()):
            old, new = recorded.get(stream), measured.get(stream)
            if stream in measured and stream in recorded and _same_reading(new, old):
                continue
            changes.append(
                _record_mismatch(
                    run,
                    phase,
                    group,
                    stream,
                    field,
                    unit,
                    old,
                    new,
                    expected_present=stream in recorded,
                    observed_present=stream in measured,
                )
            )
    if changes:
        reason += ". " + ". ".join(changes)
    raise ValueError(reason)


def _check_costing_ports(run, actual, phase, topology, *, study_ports=None):
    """Compare each purchase's registered material ports with the open case."""
    source = run.plan.d0
    for unit, (kind, ports) in metrics_engine._CS4_POINT_PORTS.items():
        operation, _ = source.operation_of(unit)
        reading = actual.operations.get(operation)
        require(
            reading is not None and reading.type == kind,
            f"{phase} {unit} costing operation {operation} differs",
        )
        for role, port, stream_id in ports:
            expected = source.streams[stream_id]
            measured = reading.ports.get(port, ())
            require(
                measured == (expected,),
                f"{phase} {unit} {role} at {operation}.{port} expected {expected}, observed {list(measured)}",
            )
        duty = source.energy_streams.get(unit)
        if duty is not None:
            require(
                reading.energy == (duty,),
                f"{phase} {unit} duty at {operation} expected {duty}, observed {list(reading.energy)}",
            )
        data = reading.data()
        topology[operation] = {
            key: data[key] for key in ("feeds", "products", "ports", "energy")
        }

    if study_ports is None:
        return
    for item, ports in study_ports.items():
        for port, bound in ports.items():
            if item == "R-101":
                operation = run.plan.beds[0].hysys_name
                connected = actual.operations[operation].feeds
            else:
                operation, _ = source.operation_of(item)
                connected = actual.operations[operation].ports.get(port, ())
            require(
                connected == (bound["stream"],),
                f"{phase} {item}.{port} differs from the bound {bound['phase']} stream {bound['stream']}",
            )


def _column_physics(run, manifest, phase):
    spec = manifest["units"]["T-101"]
    col = spec["hysys_name"]
    tray = d1.Target("tray_section", col)
    stages = _read_member(
        run, tray, "NumberOfTrays", "get", "tray_section.NumberOfTrays.get"
    )
    feeds = _read_member(
        run, tray, "FeedStages", "names", "tray_section.FeedStages.Names.get"
    )
    require(
        type(stages) is int
        and stages == spec["stages"]["value"]
        and list(feeds) == [str(spec["feed_stage"]["value"]) + "__Main Tower"],
        f"{phase} observed stage count or feed stage differs",
    )
    heater = run.plan.d0.operation_of("E-103")[0]
    upstream = run.operation(heater).ProductStream
    actual_feed = None if upstream is None else str(upstream.name)
    attached = list(d0._names(run.operation(col).AttachedFeeds))
    expected = _plain(run.plan.d0.record["structure_operations"][col]["feeds"])
    require(
        [actual_feed] == attached == expected,
        f"{phase} E-103 product is not the attached column feed",
    )
    return {
        "column_stages": stages,
        "feed_stages": list(feeds),
        "column_feed": actual_feed,
    }


def _check_flash_pressures(run, phase, pressures, inlet, outlets, drop):
    expected = {inlet: 2390, **dict.fromkeys(outlets, 2390 - drop)}
    mismatches = {
        name: expected.get(name)
        for name, value in pressures.items()
        if not evidence._finite(value)
        or (name in expected and not d1.same_value(value, expected[name]))
    }
    if not mismatches:
        # Each absolute pressure can pass its own tolerance while the observed
        # inlet-to-outlet difference still fails the registered drop tolerance.
        mismatches = {
            name: pressures[inlet] - drop
            for name in outlets
            if not d1.same_value(pressures[inlet] - pressures[name], drop)
        }
    details = [
        _record_mismatch(
            run,
            phase,
            "stream_pressures_kPa",
            name,
            "Pressure",
            "kPa",
            target,
            pressures[name],
            expected_present=target is not None,
        )
        for name, target in mismatches.items()
    ]
    reason = f"{phase} measured flash pressures differ from the 2390 kPa inlet and registered drop"
    require(not details, ". ".join([reason, *details]))


def _physical_state(
    run, ev, variables, expected_x, manifest, phase, row=None, *, variant=None
):
    """Observe the actual open case before accepting an E1/D1 scientific claim."""
    ev._check_beds()
    x = {v.id: _read_coordinate(ev, v) for v in variables.variables}
    require(
        evidence._same_coordinates(x, expected_x),
        f"{phase} candidate coordinates differ",
    )
    recycles = _recycle_state(run)
    require(
        all(v == {"ignored": False, "code": 1} for v in recycles.values()),
        f"{phase} recycle gate failed",
    )
    solving, busy, converged, _ = run.status_snapshot()
    require(
        not solving and not busy and converged, f"{phase} column or solver gate failed"
    )
    actual = d0.read_case(run.session)
    require(
        actual.property_package == manifest["completion"]["property_package"]["to"]
        and actual.components == tuple(run.plan.d0.component_order),
        f"{phase} property package or ordered components differ",
    )
    units = manifest["units"]
    col = units["T-101"]["hysys_name"]
    heater = run.plan.d0.operation_of("E-103")[0]
    vessel = units["V-103"]["hysys_name"]
    beds = [b["hysys_name"] for b in units["R-101"]["beds"]]
    mixer = next(
        h.hysys_name for _, h in run.plan.d0.substituted["R-101"] if h.type == "mixerop"
    )
    topology = {}
    for name in (heater, col, vessel, *beds, mixer):
        read = actual.operations[name].data()
        original = run.plan.d0.record["structure_operations"][name]
        for field in ("feeds", "products", "ports", "type"):
            require(
                read[field] == _plain(original[field]),
                f"{phase} {name}.{field} topology differs",
            )
        topology[name] = {k: read[k] for k in ("feeds", "products", "ports")}
    if ev._engine.costing_manifest_sha256 is not None:
        binding = ev._engine._plan.costing_binding
        study_ports = binding.study_ports if ev._full_study else None
        _check_costing_ports(run, actual, phase, topology, study_ports=study_ports)
    # D0 places a one-port side by attached names. This W9 use at paid and cold
    # checkpoints is a first native execution of the upstream product read and
    # the vessel-drop read with the solver free. No live result is registered.
    column = _column_physics(run, manifest, phase)
    segments = {}
    for bed in units["R-101"]["beds"]:
        name = bed["hysys_name"]
        count = _read_member(
            run,
            d1.Target("operation", name),
            "NumberOfSegments",
            "get",
            "pfr.NumberOfSegments.get",
        )
        require(
            type(count) is int and count == bed["specs"]["segments"]["value"],
            f"{phase} wrong bed segmentation",
        )
        segments[name] = count
    drop = run.operation(vessel).VesselPressureDrop.GetValue("kPa")
    inlet = topology[vessel]["feeds"][0]
    outlets = topology[vessel]["products"]
    actual_pressures = {
        name: run.stream(name).Pressure.GetValue("kPa") for name in (inlet, *outlets)
    }
    if ev._full_study:
        attempt = evidence._study_flash_attempt(
            variables, expected_x, x, column["column_stages"]
        )
        evidence._study_flash_check(
            attempt, variant, phase == "nominal", actual_pressures, inlet, outlets, drop
        )
    else:
        require(
            evidence._finite(drop)
            and d1.same_value(
                drop, units["V-103"]["specs"]["VesselPressureDrop"]["value"]
            ),
            f"{phase} actual flash drop differs from the physical variant",
        )
        _check_flash_pressures(run, phase, actual_pressures, inlet, outlets, drop)
    law = executor._first_release_law(run)
    if run.observed_law is not None:
        require(
            evidence._same_reactor(run.observed_law, law)
            and d1.same_value(
                law["heat_of_reaction_value"],
                run.observed_law["heat_of_reaction_value"],
            ),
            f"{phase} fresh active law or heat differs from the observed isolated law",
        )
    law["read_point"] = phase
    ev._solver = run.case.Solver
    gate, snapshot, scale, costing = ev._gate()
    require(
        gate["status"] == "ok" and scale is not None and snapshot is not None,
        f"{phase} E1 gate failed",
    )
    raw = ev._raw(x, snapshot, scale)
    ev._merge_costing(raw, costing, scale)
    point = {}
    if row is not None:
        if ev._full_study:
            operands = evidence._paid_costing_operands(
                row, ev.search_identity.search_id, scale
            )
            point["costing_point"] = asdict(operands["cost_point"])
        for field, observed in (("gate", gate), ("scale_factor", scale)):
            require(
                _same_reading(observed, row[field]),
                f"{phase} {field} differs from the paid E1 row",
            )
        expected = dict(row["raw"])
        if ev._full_study:
            require(
                expected.pop("costing_point", None) == point["costing_point"],
                f"{phase} raw belongs to another costing attempt",
            )
        _check_raw(
            run, phase, raw, expected, f"{phase} raw differs from the paid E1 row"
        )
        raw.update(point)
    return {
        "x": x,
        "units": {v.id: v.unit for v in variables.variables},
        "law": law,
        "gate": gate,
        "recycles": recycles,
        "property_package": actual.property_package,
        "components": list(actual.components),
        "topology": topology,
        **column,
        "bed_segments": segments,
        "drop_kPa": drop,
        "stream_pressures_kPa": actual_pressures,
        "scale_factor": scale,
        "raw": raw,
        "eval_id": row.get("eval_id") if row else None,
        **point,
    }


def _open_state(run):
    states = _recycle_state(run)
    require(
        all(v == {"ignored": True, "code": 2} for v in states.values()),
        "open checkpoint has an active or unconverged recycle",
    )
    for uid, state in states.items():
        run.note(
            uid, "reads", IsIgnored=state["ignored"], RecycleConvergence=state["code"]
        )


def _reference_reactor(run, nominal_inputs, verified_sha):
    """Bind the nominal case's actual active name; retain ordinary D1's strict writes."""
    current = run.plan
    rpm = run.rpm()
    rset = run.call(
        "reaction_package_manager.ReactionSets.Item.get",
        lambda: rpm.ReactionSets.Item(current.set_name),
    )
    names = run.call(
        "reaction_set.ActiveReactions.Names.get@first_release",
        lambda: rset.ActiveReactions.Names,
    )
    if isinstance(names, str):
        names = (names,)
    require(
        isinstance(names, (list, tuple))
        and len(names) == 1
        and isinstance(names[0], str)
        and names[0],
        "nominal case does not identify one active reaction",
    )
    law = replace(current.law, reaction=names[0])
    blocks = tuple(
        replace(
            block,
            steps=tuple(
                replace(step, law=law)
                if isinstance(step, d1.BuildReactionSet)
                else step
                for step in block.steps
            ),
        )
        for block in current.blocks
    )
    effective = replace(current, law=law, blocks=blocks)
    run.plan = replace(
        effective,
        manifest_sha256=nominal_inputs["manifest_sha256"],
        inputs=nominal_inputs,
    )
    observed = executor._first_release_law(run)
    observed.update(
        read_point="delivered_verified_case_copy",
        verified_case_sha256=verified_sha,
        d0_run_id=nominal_inputs["d0_run_id"],
    )
    return effective, observed


def _joint_close(run, trace):
    """P11 order_test(order=None): from verified open, one hold and one release."""
    names = ("RCY-1", "RCY-2")
    with _block(run, "close:both", run.timeouts.release_s):
        run.hold()
        require(run.session.held, "simultaneous closure requires a single solver hold")
        trace.append({"event": "held", "recycles_ignored": list(names)})
        for uid in names:
            run.write(
                d1.Write(
                    d1.Target("operation", uid),
                    "IsIgnored",
                    "put",
                    False,
                    "recycle.IsIgnored.put",
                    "recycle.IsIgnored.get",
                )
            )
            trace.append(
                {
                    "event": "unignore",
                    "name": uid,
                    "held": run.session.held,
                    "read_back": run.objects[uid]["writes"][-1]["read_back"],
                }
            )
        run.release("close both recycles")
        trace.append(
            {
                "event": "release",
                "polls": run.solves[-1]["polls"],
                "outcome": run.solves[-1]["outcome"],
            }
        )
    with _block(run, "observed:both", run.timeouts.gate_s):
        solving, busy, converged, codes = run.status_snapshot()
        require(
            tuple(run.plan.recycles) == names,
            "wrong order of simultaneous recycle status handles",
        )
        raw = _recycle_state(run)
        require(
            all(not value["ignored"] for value in raw.values()),
            "both recycles must be active",
        )
        codes = tuple(raw[uid]["code"] for uid in names)
        for uid, code in zip(names, codes, strict=True):
            run.note(uid, "reads", **{"observed:both.RecycleConvergence": code})
        run.note(run.plan.column, "reads", **{"observed:both.converged": converged})
        trace.append(
            {
                "event": "read",
                "solver_idle": not solving and not busy,
                "column_converged": converged,
                "recycle_codes": dict(zip(names, codes, strict=True)),
                "recycle_state": raw,
            }
        )
        if solving or busy or not converged or any(c != 1 for c in codes):
            raise executor._ProtocolStop(
                run.block, "the joint release left an unconverged column or recycle"
            )


def _closed_reads(run, variant, ob, subject, ctrl):
    key, choice = variant["entry_id"], variant["choice"]
    if key == evidence._SEGMENTS:
        n = {"40 segments per bed": 40, "80 segments per bed": 80}[choice]
        for bed in run.plan.beds:
            _read_member(
                run,
                d1.Target("operation", bed.hysys_name),
                "NumberOfSegments",
                "get",
                "pfr.NumberOfSegments.get",
                n,
            )
        ob["access"] = "pfr.NumberOfSegments.get"
        return {"bed_segments": {bed.hysys_name: n for bed in run.plan.beds}}
    if key == evidence._STAGES:
        n, feed = evidence._STAGE_FEEDS[choice]
        target = d1.Target("tray_section", run.plan.column)
        _read_member(
            run, target, "NumberOfTrays", "get", "tray_section.NumberOfTrays.get", n
        )
        _read_member(
            run,
            target,
            "FeedStages",
            "names",
            "tray_section.FeedStages.Names.get",
            (f"{feed}__Main Tower",),
        )
        return {"column_stages": n, "feed_stage": feed}
    if key == evidence._PRESSURE:
        snapshot, _ = executor._snapshot(run)
        ob["snapshot"] = snapshot
        return evidence._pressure_inputs(deepcopy(subject.manifest), ob)
    if key == evidence._PACKAGE:
        ob["case_reading"] = d0.read_case(run.session, log=run.log).data()
        return evidence._package_inputs(deepcopy(subject.manifest), ob, ctrl)
    return {
        "closure_order": ["both together"]
        if choice == "both together"
        else ["RCY-2", "RCY-1"]
    }


class _ObservedEvaluator(e1.Evaluator):
    """Observe the paid case immediately before the ordinary E2 calculation."""

    before_cost = None

    def _run_engine(self, raw, *, scale_factor=None, cost_point=None):
        if self._full_study:
            if self.before_cost is not None:
                self.before_cost(raw, scale_factor=scale_factor, cost_point=cost_point)
            return super()._run_engine(
                raw, scale_factor=scale_factor, cost_point=cost_point
            )
        if self.before_cost is not None:
            self.before_cost(raw)
        return super()._run_engine(raw)


def _evaluator(
    session,
    run,
    physical,
    variables,
    settings,
    base,
    folder,
    run_id,
    base_id,
    effective,
    *,
    modelling_register_sha256=None,
):
    engine, raw, utilities = _engine(
        physical,
        run.plan,
        effective,
        settings,
        modelling_register_sha256=modelling_register_sha256,
    )
    return _ObservedEvaluator(
        session=session,
        lookup=executor.case_lookup(session, run.plan),
        base_case_path=base,
        search_folder=folder,
        variables=variables,
        inputs=run.plan.gate_inputs,
        settings=settings,
        run_id=run_id,
        base_case_id=base_id,
        manifest_sha256=run.plan.manifest_sha256,
        search_settings=physical.search_settings,
        reporting_settings=physical.reporting_settings,
        bed_areas_m2=physical.bed_areas_m2,
        reference_flows_kgmole_h=physical.reference_flows_kgmole_h,
        bed_void_fractions=physical.bed_void_fractions,
        raw_reads=raw,
        utilities=utilities,
        metrics_engine=engine,
        ladder=recovery.Ladder(hysys_gone=lambda: session.app is None, clock=run.clock),
        clock=run.clock,
        sleep=run.sleep,
    )


def _require_native_recipe(subject):
    if metrics_engine.full_study_selected(subject.settings):
        evidence._require_full_study_native(
            parse_variables(subject.variables),
            subject.verify_row["x"],
            subject.manifest["units"]["T-101"]["stages"]["value"],
        )


def observe_native(
    *,
    subject,
    build,
    physical,
    session,
    authority,
    workspace,
    timeouts,
    clock=time.monotonic,
    sleep=time.sleep,
):
    """Perform the registered recipe from a checked D0 build, then cold-verify the candidate.

    The changed D0 build for a tray/feed or package variant can be prepared by
    prepare_completion. Remaining variants may use the already authenticated nominal D0
    output. No existing closed reactor case is used for a package change.
    """
    began = clock()
    require(isinstance(timeouts, d1.D1Timeouts), "all block deadlines required")
    variant = subject.variant()
    _require_native_recipe(subject)
    require(
        variant["entry_id"] in evidence._NATIVE_READERS,
        "no native W9 recipe for this choice",
    )
    manifest, basis, variables = _variant_inputs(subject, build.nominal_design_basis)
    intent = observation_intent(
        subject, build=build, physical=physical, timeouts=timeouts
    )
    _check_timeouts((e1._setting(subject.settings, "optimizer.eval_timeout_s")[0],))
    _borrow_token(session)
    ctrl, folder = _release(authority, intent, workspace)
    nominal_plan, plan, copy, lineage = _build_sources(
        subject, build, manifest, basis, physical, folder
    )
    # Individual COM calls are written immediately. The final packet binds the actual log bytes.
    log_path = folder / "observation.jsonl"
    with log_path.open("xb") as stream:

        def log(kind, entry):
            stream.write(canonical_json({"event": kind, "data": _plain(entry)}) + b"\n")
            stream.flush()

        owner = _IsolatedSession(session, folder, log)
        owner.allow(copy.path, copy.sha256)
        run = _new_run(owner, plan, timeouts, log, folder, clock, sleep)
        try:
            reference = subject.case.copy_to(folder / "nominal_verified_copy.hsc")
            owner.allow(reference.path, reference.sha256)
            with _block(
                run, "read verified nominal reactor on its copy", timeouts.read_s
            ):
                owner.open(reference.path)
                run.plan = nominal_plan
                nominal_reader = folder / "nominal_read"
                nominal_reader.mkdir()
                nominal_variables = parse_variables(subject.variables)
                with _evaluator(
                    owner,
                    run,
                    physical,
                    nominal_variables,
                    subject.settings,
                    reference.path,
                    nominal_reader,
                    ctrl["attempt_id"],
                    ctrl["attempt_id"],
                    subject.manifest,
                    modelling_register_sha256=subject.register_pin(),
                ) as ev:
                    require(
                        ev.inputs_sha256
                        == subject.verify_row["evaluator_inputs_sha256"],
                        "nominal E1 physical inputs differ from the actual producing row",
                    )
                    # D1 can call the reaction by its logical name. Adapt to the
                    # single active reaction proven by the actual verified case.
                    run.plan = plan
                    adapted, reference_law = _reference_reactor(
                        run, build.nominal_d1_inputs, reference.sha256
                    )
                    run.plan = replace(nominal_plan, law=adapted.law)
                    lineage["physical_checks"] = {
                        "nominal": _physical_state(
                            run,
                            ev,
                            nominal_variables,
                            subject.verify_row["x"],
                            subject.manifest,
                            "nominal",
                            subject.verify_row,
                            variant=variant,
                        )
                    }
                    original_x = lineage["physical_checks"]["nominal"]["x"]
                    lineage.update(
                        nominal_evaluator_inputs_sha256=ev.inputs_sha256,
                        observed_nominal_x=original_x,
                    )
                run.plan = adapted
                lineage["nominal_observed_law"] = reference_law
                lineage["observed_nominal_copy_sha256"] = reference.sha256
            _close_if_open(owner, timeouts.read_s)
            with _block(run, "open isolated D0 output", timeouts.read_s):
                owner.open(copy.path)
            data = _observe_on_open(
                run,
                subject,
                build,
                physical,
                variables,
                manifest,
                basis,
                variant,
                ctrl,
                lineage,
            )
        except (Exception, KeyboardInterrupt) as error:
            data = _native_stop(
                run,
                subject,
                build,
                variables,
                manifest,
                basis,
                variant,
                ctrl,
                lineage,
                error,
            )
        try:
            _close_if_open(owner, timeouts.read_s)
        except (Exception, KeyboardInterrupt) as error:
            if "procedural_stop" in data[1]:
                data[1]["cleanup_error"] = {
                    "type": type(error).__name__,
                    "reason": str(error),
                }
            else:
                data = _native_stop(
                    run,
                    subject,
                    build,
                    variables,
                    manifest,
                    basis,
                    variant,
                    ctrl,
                    lineage,
                    error,
                    stage="closing borrowed case",
                )
        os.fsync(stream.fileno())
    controls, ob = data
    _account_native(folder, controls, ob, run, clock() - began)
    ob["accounting"]["d0_wall_s"] = lineage["completion_accounting"]["wall_s"]
    ob["run_log_sha256"] = hashlib.sha256(log_path.read_bytes()).hexdigest()
    controls.update(
        authority_ref=ctrl["authority_ref"],
        authority_sha256=authority.sha256,
        procedure_version=PROCEDURE_VERSION,
        attempt_id=ctrl["attempt_id"],
        intent_sha256=ctrl["intent_sha256"],
        subject=intent["subject"],
    )
    return _publish(folder, "isolated_native", intent["subject"], controls, ob)


def _native_stop(
    run,
    subject,
    build,
    variables,
    manifest,
    basis,
    variant,
    control,
    lineage,
    error,
    stage=None,
):
    uid = control["attempt_id"]
    ctrl = _native_controls(subject, build, variables, manifest, basis, variant, uid)
    stage = (
        stage or getattr(error, "block", None) or run.block or "opening isolated case"
    )
    reason = str(getattr(error, "reason", error)) or type(error).__name__
    causes = []
    cause = error
    while cause is not None and all(cause is not earlier for earlier in causes):
        causes.append(cause)
        cause = cause.__cause__ or cause.__context__
    operating = stage.startswith(("close:", "column:", "observed:", "e1_"))
    attributable = operating and any(
        isinstance(e, (executor._ProtocolStop, e1.SessionTimeout))
        or e1.gate.is_com_error(e)
        for e in causes
    )
    stop = {
        "stage": stage,
        "disposition": "failed" if attributable else "incomplete",
        "reason": reason,
        "exception_type": type(error).__name__,
    }
    run.log("w9.stop", stop)
    lineage["case_opens"] = list(run.session.opens)
    ctrl["origin_sha256"] = _sha(lineage)
    return ctrl, {
        "origin": lineage,
        "procedural_stop": stop,
        "physical_checks": lineage.get("physical_checks", {}),
        "joint_trace": lineage.get("closure_trace", []),
        "blocks": run.blocks,
        "solves": run.solves,
        "objects": run.objects,
        "d1_inputs": _plain(run.plan.inputs),
        "accounting": {},
    }


def _disk_sha(path):
    with stable_reader(_regular(path)) as stream:
        return signature(stream)[0]


def _spent_e1(rows):
    if any(
        type(r.get("n_solves")) is not int
        or r["n_solves"] < 0
        or r["n_solves"]
        and (not evidence._finite(r.get("solve_s")) or r["solve_s"] < 0)
        for r in rows
    ):
        return None
    return sum(r["solve_s"] * r["n_solves"] for r in rows if r["n_solves"])


def _paid_work(log, rows):
    calls = [e for e in log if e["event"] in ("w9.e1.start", "w9.e1.end")]
    starts = [e["data"] for e in calls if e["event"] == "w9.e1.start"]
    ends = [e["data"] for e in calls if e["event"] == "w9.e1.end"]
    row_ids = [r["eval_id"] for r in rows]
    complete = (
        [(e["event"], e["data"].get("stage")) for e in calls]
        == [
            (event, s["stage"])
            for s in starts
            for event in ("w9.e1.start", "w9.e1.end")
        ]
        and all(
            type(e.get("served")) is bool
            and type(e.get("eval_id")) is int
            and e["eval_id"] in row_ids
            for e in ends
        )
        and [e["eval_id"] for e in ends if not e["served"]] == row_ids
    )
    return {
        "rows": [
            {
                "eval_id": r["eval_id"],
                "origin": r["origin"],
                "gate_status": r["gate"]["status"],
            }
            for r in rows
        ],
        "paid_search_rows": sum(r["origin"] in e1.SEARCH_ORIGINS for r in rows),
        "total_e1_rows": len(rows),
        "e1_starts": starts,
        "e1_solve_s": _spent_e1(rows) if complete else None,
    }


def _log_records(path):
    return [
        json.loads(line) for line in _regular(path).read_bytes().splitlines() if line
    ]


def _wall_read(raw, subtotals):
    valid = (
        evidence._finite(raw)
        and raw >= 0
        and all(evidence._finite(x) and x >= 0 for x in subtotals)
    )
    if not valid:
        return None
    subtotal = sum(subtotals)
    return raw if (raw > 0 or subtotal == 0) and raw + 0.0001 >= subtotal else None


def _account_native(folder, ctrl, ob, run, wall):
    log = _log_records(folder / "observation.jsonl")
    ledger = folder / "isolated_search" / e1.LEDGER_NAME
    rows = _log_records(ledger) if ledger.is_file() else []
    if ledger.is_file():
        ctrl["ledger_sha256"] = _disk_sha(ledger)
    work = _paid_work(log, rows)
    block_times = [b["seconds"] for b in run.blocks]
    work["d1_seconds"] = (
        sum(block_times)
        if all(evidence._finite(x) and x >= 0 for x in block_times)
        else None
    )
    work["d1_blocks"] = len(run.blocks)
    # Persisted row times bound the elapsed wall even if another started solve
    # did not reach its row. In that case the total E1 solve time is unknown.
    work["observation_wall_s"] = _wall_read(wall, [work["d1_seconds"], _spent_e1(rows)])
    work["clock_observation_s"] = wall if evidence._finite(wall) else None
    ob["accounting"].update(work)
    ctrl["checkpoint_files"] = {}
    for key, name in (
        ("open", "candidate_open.hsc"),
        ("closed_base", "scenario_base.hsc"),
    ):
        if (folder / name).is_file():
            ctrl["checkpoint_files"][key] = name
    for r in reversed(rows):
        if (
            r["origin"] == "verify"
            and type(r.get("verifies")) is int
            and e1.converged(r)
        ):
            name = f"isolated_search/{e1.VERIFIED_DIR}/{r['verifies']}.hsc"
            if (folder / name).is_file():
                ctrl["checkpoint_files"]["reporting"] = name
            break
    for key, name in ctrl["checkpoint_files"].items():
        digest = _disk_sha(folder / name)
        require(
            ctrl["checkpoints"].get(key, digest) == digest,
            "claimed checkpoint bytes changed before terminal accounting",
        )
        ctrl["checkpoints"][key] = digest


def _native_controls(subject, build, variables, manifest, basis, variant, uid):
    effective_id = e1.search_identity(
        manifests.manifest_sha256(manifest), variables, subject.settings
    )
    module, method = evidence._native_reader(variant)
    return {
        "producer": "sketch2sim.optim.evaluator.Evaluator",
        "producer_sha256": evidence._source_pin("evaluator.py"),
        "reader": f"sketch2sim.optim.{module}.{method}",
        "reader_sha256": evidence._source_pin(f"{module}.py"),
        "nominal_manifest": subject.manifest,
        "effective_manifest": manifest,
        "nominal_design_basis": build.nominal_design_basis,
        "effective_design_basis": basis.model_dump(mode="json"),
        "nominal_d1_inputs": build.nominal_d1_inputs,
        "settings": subject.settings,
        "nominal_variables": subject.variables,
        "variables": variables.as_json(),
        "nominal_search": subject.search,
        "scenario_search": {
            "search_id": effective_id.search_id,
            **effective_id.as_dict(),
        },
        "nominal_calibration_rows": subject.calibration_rows,
        "calibration_c0": subject.calibration_c0,
        "epsilon_g": subject.search.get("epsilon_g"),
        "uncertainty_basis": subject.uncertainty_basis,
        "isolated_search_id": effective_id.search_id,
        "isolated_run_id": uid,
        "isolated_base_id": uid,
        "checkpoints": {},
    }


def _observe_on_open(
    run, subject, build, physical, variables, manifest, basis, variant, control, lineage
):
    uid = control["attempt_id"]
    stage = next(
        i for i, b in enumerate(run.plan.blocks) if b.name.startswith("close:")
    )
    for block in run.plan.blocks[:stage]:
        _execute_d1_block(run, block)
        if block.name == "release" and run.observed_law is None:
            with _block(run, "observed law after first release", run.timeouts.read_s):
                run.observed_law = executor._first_release_law(run)
    require(run.observed_law is not None, "no observed active law in the rebuilt case")
    require(
        evidence._same_reactor(lineage["nominal_observed_law"], run.observed_law)
        and d1.same_value(
            run.observed_law["heat_of_reaction_value"],
            lineage["nominal_observed_law"]["heat_of_reaction_value"],
        ),
        "rebuilt reactor differs from the observed nominal law or attachments",
    )
    search = run.out / "isolated_search"
    search.mkdir()
    prep = run.out / "coordinate_check"
    prep.mkdir()
    # E1's actual physically typed writes include its length, ratio and tee
    # conversions. This temporary E1 only binds handles. It never evaluates a row.
    base = run.out / "scenario_base.hsc"
    with _evaluator(
        run.session,
        run,
        physical,
        variables,
        subject.settings,
        base,
        prep,
        uid,
        uid,
        manifest,
        modelling_register_sha256=subject.register_pin(),
    ) as ev:
        observed = _candidate(run, ev, subject.verify_row["x"], variables)
    with _block(run, "open candidate checkpoint", run.timeouts.release_s):
        run.release("open candidate before recycle closure")
        _open_state(run)
    checkpoint, checkpoint_sha = _save_closed_file(run, "candidate_open.hsc")
    with _block(run, "reopen candidate checkpoint", run.timeouts.read_s):
        run.session.open(checkpoint)
        _open_state(run)
        with _evaluator(
            run.session,
            run,
            physical,
            variables,
            subject.settings,
            base,
            prep,
            uid,
            uid,
            manifest,
            modelling_register_sha256=subject.register_pin(),
        ) as reader:
            reopened = {v.id: _read_coordinate(reader, v) for v in variables.variables}
        require(
            evidence._same_coordinates(reopened, subject.verify_row["x"]),
            "reopened candidate vector differs",
        )
        run.hold()
    lineage.update(
        open_checkpoint_sha256=checkpoint_sha,
        candidate_x=observed,
        reopened_candidate_x=reopened,
        verified_candidate_x=subject.verify_row["x"],
        opened_completed_sha256=run.plan.inputs["completed_case_sha256"],
        observed_law=run.observed_law,
    )
    closed_status = None
    group_trace = []
    lineage["closure_trace"] = group_trace
    try:
        if (
            variant["entry_id"] == evidence._CLOSURE
            and variant["choice"] == "both together"
        ):
            _joint_close(run, group_trace)
        else:
            plateau = set()
            for block in run.plan.blocks[stage:]:
                _execute_d1_block(run, block)
                if block.name.startswith(("close:", "column:")):
                    plateau.add(block.name.split(":", 1)[1])
                    with run.session.deadline(run.timeouts.gate_s):
                        statuses = _recycle_state(run)
                    group_trace.append(
                        {"event": "plateau", "stage": block.name, "recycles": statuses}
                    )
                    if any(
                        statuses[n]["ignored"] != (n not in plateau)
                        or n not in plateau
                        and statuses[n]["code"] != 2
                        or n in plateau
                        and statuses[n]["code"]
                        not in ((1,) if block.name.startswith("column:") else (1, 3))
                        for n in statuses
                    ):
                        raise executor._ProtocolStop(
                            block.name, "the measured recycle plateau differs"
                        )
    except executor._ProtocolStop as error:
        closed_status = {
            "status": "failed",
            "stopped_at": error.block,
            "stop_reason": error.reason,
        }
        if (
            variant["entry_id"] != evidence._CLOSURE
            or run.blocks[-1]["outcome"] == "ok"
        ):
            # A W9 plateau read can fail after D1's own block completed. Record
            # that measured procedure stop without attributing it to D1's block.
            raise
    controls = _native_controls(
        subject, build, variables, manifest, basis, variant, uid
    )
    controls["checkpoints"] = {"open": checkpoint_sha}
    lineage["procedure"] = {
        "version": PROCEDURE_VERSION,
        "variant_key": subject.variant_key,
        "attempt_id": uid,
        "workspace": str(run.out),
        "ledger": "isolated_search",
        "candidate_open_path": "candidate_open.hsc",
    }
    observation = {
        "joint_trace": group_trace,
        "origin": lineage,
        "objects": run.objects,
        "blocks": run.blocks,
        "solves": run.solves,
        "d1_inputs": _plain(run.plan.inputs),
    }
    observation["physical_checks"] = lineage["physical_checks"]
    if closed_status:
        stop = {
            "stage": closed_status["stopped_at"],
            "disposition": "failed",
            "reason": closed_status["stop_reason"],
            "exception_type": "_ProtocolStop",
        }
        observation["procedural_stop"] = stop
        run.log("w9.stop", stop)
        controls["producer"] = "sketch2sim.optim.specification_exec._Run"
        controls["producer_sha256"] = evidence._source_pin("specification_exec.py")
        controls["common_process"] = {
            "closure_order": ["both together"]
            if variant["choice"] == "both together"
            else ["RCY-2", "RCY-1"]
        }
        lineage["case_opens"] = list(run.session.opens)
        controls["origin_sha256"] = _sha(lineage)
        observation.update(
            startup_outcome=closed_status,
            accounting={
                "paid_search_rows": 0,
                "total_e1_rows": 0,
                "d1_blocks": len(run.blocks),
                "d1_seconds": sum(b["seconds"] for b in run.blocks),
            },
            effective_process_sha256=_sha(controls["common_process"]),
        )
        return controls, observation
    with _block(run, "check closed base", run.timeouts.gate_s):
        solving, busy, converged, codes = run.status_snapshot()
        require(
            not solving and not busy and converged and all(c == 1 for c in codes),
            "incomplete closed scenario base",
        )
    base, base_sha = _save_closed_file(run, base.name)
    with _evaluator(
        run.session,
        run,
        physical,
        variables,
        subject.settings,
        base,
        search,
        uid,
        uid,
        manifest,
        modelling_register_sha256=subject.register_pin(),
    ) as ev:
        with _block(run, "read closed base for E1", run.timeouts.snapshot_s):
            run.session.open(base)
            lineage["physical_checks"]["closed_base"] = _physical_state(
                run,
                ev,
                variables,
                subject.verify_row["x"],
                manifest,
                "closed_base",
                variant=variant,
            )

        def evaluate(stage, request):
            run.block = stage
            run.log("w9.e1.start", {"stage": stage, "origin": request.origin})

            def before_cost(raw, *, scale_factor=None, cost_point=None):
                with run.session.deadline(run.timeouts.snapshot_s):
                    live = _physical_state(
                        run, ev, variables, request.x, manifest, stage, variant=variant
                    )
                expected = dict(raw)
                if ev._full_study:
                    require(
                        evidence._finite(scale_factor)
                        and scale_factor > 0
                        and live["scale_factor"] == scale_factor
                        and cost_point is not None
                        and cost_point.valid()
                        and cost_point.search_id == ev.search_identity.search_id
                        and cost_point.run_id == ev.run_id
                        and cost_point.eval_id == ev.ledger.next_eval_id(),
                        f"{stage} independently observed scale or producing costing point differs",
                    )
                    require(
                        expected.pop("costing_point", None) == asdict(cost_point),
                        f"{stage} raw belongs to another costing attempt",
                    )
                _check_raw(
                    run,
                    stage,
                    live["raw"],
                    expected,
                    f"{stage} solved E2 operands differ before pricing",
                )
                if ev._full_study:
                    # Attach attribution after the independent gate, native ports and
                    # scaled reads have matched the actual successful attempt.
                    live["costing_point"] = asdict(cost_point)
                    live["raw"]["costing_point"] = asdict(cost_point)
                lineage["physical_checks"]["cost_" + stage] = live

            ev.before_cost = before_cost
            obtained = ev.evaluate(request)
            run.log(
                "w9.e1.end",
                {
                    "stage": stage,
                    "eval_id": obtained.row["eval_id"],
                    "served": obtained.served,
                },
            )
            return obtained

        initial = evaluate("e1_base", ev.base_request())
        require(
            not initial.served, "isolated E1 base was served from a preexisting ledger"
        )
        if not e1.converged(initial.row):
            raise executor._ProtocolStop("e1_base", "isolated base evaluation failed")
        candidate = evaluate(
            "e1_candidate", e1.Request(subject.verify_row["x"], "init")
        )
        if not e1.converged(candidate.row):
            raise executor._ProtocolStop(
                "e1_candidate", "isolated candidate has no converged local E1 subject"
            )
        with _block(run, "read paid E1 candidate", run.timeouts.snapshot_s):
            lineage["physical_checks"]["paid_candidate"] = _physical_state(
                run,
                ev,
                variables,
                candidate.row["x"],
                manifest,
                "paid_candidate",
                candidate.row,
                variant=variant,
            )
        before_verify = len(run.session.opens)
        measured = evaluate(
            "e1_verify",
            e1.Request(subject.verify_row["x"], "verify", candidate.row["eval_id"]),
        )
        verify_opens = run.session.opens[before_verify:]
        require(
            verify_opens == [{"path": base.name, "sha256": base_sha}],
            "reporting assessment did not reopen this specific isolated base",
        )
        require(
            not measured.served,
            "new isolated reporting request was served from an unrelated attempt",
        )
        row = dict(measured.row)
        log_counts = {
            "base_eval_id": initial.row["eval_id"],
            "candidate_eval_id": candidate.row["eval_id"],
            "candidate_served": candidate.served,
            "verify_eval_id": row["eval_id"],
            "paid_search_rows": ev.ledger.search_row_count(),
            "total_e1_rows": len(ev.ledger.rows),
            "d1_blocks": len(run.blocks),
            "d1_seconds": sum(b["seconds"] for b in run.blocks),
            "e1_solve_s": _spent_e1(ev.ledger.rows),
        }
        log = run.log
        log("isolated_e1", log_counts)
        if not e1.converged(row):
            raise executor._ProtocolStop(
                "e1_verify",
                "isolated reporting assessment did not produce a closed saved candidate",
            )
        with _block(run, "read paid E1 verification", run.timeouts.snapshot_s):
            lineage["physical_checks"]["paid_verify"] = _physical_state(
                run,
                ev,
                variables,
                row["x"],
                manifest,
                "paid_verify",
                row,
                variant=variant,
            )
        input_digest = ev.inputs_sha256
    _close_if_open(run.session, run.timeouts.read_s)
    saved = search / e1.VERIFIED_DIR / f"{candidate.row['eval_id']}.hsc"
    with stable_reader(saved) as stream:
        saved_sha, size = signature(stream)
    require(size > 0, "empty isolated E1 reporting save")
    run.session.allow(saved, saved_sha)
    observation.update(
        row=row,
        scenario_case_sha256=saved_sha,
        readback_case_sha256=saved_sha,
        objective_units=evidence.UNITS,
        slack_units={
            k: c.slack_unit for k, c in variables.outcome_constraints().items()
        },
        accounting=log_counts,
    )
    controls.update(
        ledger_sha256=hashlib.sha256(_ledger_bytes(search)).hexdigest(),
        scenario_subject_id=candidate.row["eval_id"],
        scenario_row_sha256=_sha(row),
        saved_scenario_case_sha256=saved_sha,
        scenario_evaluator_inputs_sha256=input_digest,
    )
    with _block(run, "reopen saved reporting observation", run.timeouts.snapshot_s):
        run.session.open(saved)
        with _evaluator(
            run.session,
            run,
            physical,
            variables,
            subject.settings,
            base,
            prep,
            uid,
            uid,
            manifest,
            modelling_register_sha256=subject.register_pin(),
        ) as reader:
            lineage["physical_checks"]["reporting"] = _physical_state(
                run,
                reader,
                variables,
                row["x"],
                manifest,
                "reporting",
                row,
                variant=variant,
            )
        common = _closed_reads(run, variant, observation, subject, controls)
    lineage.update(
        scenario_base_sha256=base_sha,
        reported_case_sha256=saved_sha,
        reporting_open=verify_opens[0],
        local_subject={
            "run_id": candidate.row["run_id"],
            "base_case_id": candidate.row["base_case_id"],
            "eval_id": candidate.row["eval_id"],
            "x": candidate.row["x"],
            "gate_status": candidate.row["gate"]["status"],
            "origin": candidate.row["origin"],
        },
        case_opens=list(run.session.opens),
    )
    controls["checkpoints"].update(closed_base=base_sha, reporting=saved_sha)
    controls.update(common_process=common, origin_sha256=_sha(lineage))
    observation["effective_process_sha256"] = _sha(common)
    return controls, observation


@dataclass(frozen=True)
class ForkSource:
    """Original unsolved, pre-D0 build and both IR files, independently pinned."""

    case: PinnedFile
    unit_view: PinnedFile
    topology: PinnedFile
    nominal_d0: PinnedFile
    design_basis: dict
    utilities: Mapping

    def matching_inputs(self, subject):
        record = self.nominal_d0.read_json()
        origin = _nominal_inputs(subject, record)
        basis = parse_design_basis(self.design_basis)
        require(
            _sha(basis.model_dump(mode="json")) == origin.get("design_basis_sha256"),
            "the supplied design basis differs from the subject's original D1 basis",
        )
        nominal = record["inputs"]
        hashes = nominal["hashes"]
        for key in ("case", "unit_view", "topology"):
            require(
                getattr(self, key).sha256 == hashes[key],
                "D0 source is not the nominal fork " + key,
            )
        require(
            hashes["completion_block"]
            == completion_run.read_block(subject.manifest["completion"]).sha256,
            "nominal D0 source did not build this completion recipe",
        )
        return nominal


def completion_intent(subject, source, timeouts):
    """Pre-run authority for the separate D0 build. It cannot authorize D1 or E1."""
    source.matching_inputs(subject)
    _check_timeouts(timeouts.record().values())
    require(
        isinstance(timeouts, completion_run.D0Timeouts),
        "explicit D0 block deadlines are required",
    )
    return {
        "procedure_version": PROCEDURE_VERSION,
        "operation": "independent W9 D0 completion",
        "subject": subject.binding(),
        "source_pins": {
            key: getattr(source, key).sha256
            for key in ("case", "unit_view", "topology", "nominal_d0")
        },
        "nominal_d1_record": subject.nominal_base.record.sha256,
        "nominal_base": subject.nominal_base.case.sha256,
        "settings": _sha(source.utilities),
        "basis": _sha(source.design_basis),
        "timeouts": timeouts.record(),
        "code": {
            name: evidence._source_pin(name)
            for name in (
                "scenario_observation.py",
                "completion_exec.py",
                "completion_run.py",
            )
        },
    }


def prepare_completion(
    *, subject, source, session, authority, workspace, timeouts, clock=time.monotonic
):
    """Run D0 only on the same unsolved pre-completion fork and authoritative IR."""
    started = clock()
    _require_native_recipe(subject)
    intent = completion_intent(subject, source, timeouts)
    manifest, basis, _ = _variant_inputs(subject, source.design_basis)
    block = completion_run.read_block(manifest["completion"])
    arguments = manifests.d0_arguments(
        manifests.parse_manifest(manifest),
        energy_units=block.energy_units,
        utilities=source.utilities,
    )
    before = source.matching_inputs(subject)
    nominal = manifests.d0_arguments(
        manifests.parse_manifest(subject.manifest),
        energy_units=completion_run.read_block(
            subject.manifest["completion"]
        ).energy_units,
        utilities=source.utilities,
    )
    require(
        before["arguments"] == nominal,
        "nominal D0 arguments do not match the supplied fork configuration",
    )
    _borrow_token(session)
    control, folder = _release(authority, intent, workspace)
    try:
        return _complete_candidate(
            subject,
            source,
            session,
            timeouts,
            clock,
            started,
            intent,
            basis,
            block,
            arguments,
            before,
            control,
            folder,
            authority,
        )
    except (Exception, KeyboardInterrupt) as error:
        path = folder / "d0_observation.jsonl"
        records = _log_records(path) if path.is_file() else []
        last = records[-1] if records else {}
        elapsed = clock() - started
        receipt = {
            "scope": "interrupted W9 D0 completion",
            "attempt_id": control["attempt_id"],
            "subject": intent["subject"],
            "authority_sha256": authority.sha256,
            "intent_sha256": control["intent_sha256"],
            "last_event": last,
            "reason": str(error),
            "wall_s": _wall_read(elapsed, []),
            "log_sha256": _disk_sha(path) if path.is_file() else None,
        }
        _write_once(folder / "completion_failure.json", canonical_json(receipt))
        raise


def _complete_candidate(
    subject,
    source,
    session,
    timeouts,
    clock,
    started,
    intent,
    basis,
    block,
    arguments,
    before,
    control,
    folder,
    authority,
):
    run_name = "build"
    if "capex_inputs" in subject.settings:
        # D0 records its study from this folder name. Keep the authenticated
        # study inside the new, independently registered attempt directory.
        run_name = source.nominal_d0.read_json().get("run_name")
        require(run_name == "m1_cs4", "scoped W9 costing requires the original cs4 D0")
    run_folder = RunFolder(folder, run_name)
    run_folder.fork_output_dir.mkdir(parents=True)
    run_folder.fork_log_dir.mkdir(parents=True)
    copy = source.case.copy_to(run_folder.fork_output_dir / "unsolved.hsc")
    for key, filename in (
        ("unit_view", "step7_unit_view.json"),
        ("topology", "step9_topology.json"),
    ):
        getattr(source, key).copy_to(run_folder.fork_log_dir / filename)
    with (folder / "d0_observation.jsonl").open("xb") as stream:

        def log(event, record):
            stream.write(
                canonical_json({"event": event, "data": _plain(record)}) + b"\n"
            )
            stream.flush()

        owner = _IsolatedSession(session, folder, log)
        owner.allow(copy.path, copy.sha256)
        ir = completion_run.load_ir(run_folder)
        require(
            ir.files
            == {
                "step7_unit_view.json": source.unit_view.sha256,
                "step9_topology.json": source.topology.sha256,
            },
            "D0 IR bytes changed",
        )
        try:
            result = completion_run.run_d0(
                owner,
                folder=run_folder,
                run_id=control["attempt_id"],
                case_path=copy.path,
                ir=ir,
                block=block.mapping(),
                required=basis.components.required,
                package=basis.property_package.name,
                timeouts=timeouts,
                log=log,
                **arguments,
            )
        finally:
            _close_if_open(owner, timeouts.close_s)
    require(
        result.outcome == "completed" and result.record and result.case,
        "isolated D0 stopped: see the attempt's report",
    )
    record = PinnedFile(
        result.record, hashlib.sha256(result.record.read_bytes()).hexdigest()
    )
    observed = record.read_json()
    completed = PinnedFile(result.case, observed["completed_case"]["sha256"])
    completed.verify()
    require(
        observed["basis_change"]["reaction_sets"] == []
        and observed["basis_change"]["package_after"] == basis.property_package.name,
        "isolated D0 completion did not establish the required property package",
    )
    receipt = {
        "scope": "independent W9 D0 completion",
        "subject": subject.binding(),
        "intent_sha256": control["intent_sha256"],
        "authority_sha256": authority.sha256,
        "attempt_id": control["attempt_id"],
        "record_sha256": record.sha256,
        "completed_sha256": completed.sha256,
        "sources": {k: before["hashes"][k] for k in ("case", "unit_view", "topology")},
        "wall_s": _wall_read(clock() - started, []),
        "log_sha256": hashlib.sha256(
            (folder / "d0_observation.jsonl").read_bytes()
        ).hexdigest(),
    }
    body = canonical_json(receipt)
    _write_once(folder / "completion_observation.json", body)
    return (
        record,
        completed,
        PinnedFile(
            folder / "completion_observation.json", hashlib.sha256(body).hexdigest()
        ),
    )
