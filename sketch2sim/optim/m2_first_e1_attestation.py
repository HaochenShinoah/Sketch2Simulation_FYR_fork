"""One dedicated cs4 first E1 may bind the accepted Run 6 producer without a permanent D15 store."""

from __future__ import annotations

import json
import os
import re
from contextlib import ExitStack, contextmanager
from dataclasses import asdict, dataclass
from pathlib import Path
from threading import current_thread
from uuid import UUID, uuid4

from . import m2_run6_evidence as run6
from .m2_invocation import (
    MissingSource,
    OwnedFolder,
    require,
    safe,
    signature,
    single_invocation,
    stable_reader,
)
from .run_folder import rename_open_file, write_json_atomic

STUDY = run6.ROOT / "runs/cs4_first_e1_run6"
PREFIX = "cs4-first-e1-only-"
FILENAME = "base_attestation.json"


@dataclass(frozen=True)
class _Source:
    claim: Path
    producer: Path
    registration_uuid: str
    d1_run_id: str
    base_sha256: str
    size: int
    manifest_sha256: str
    manifest_file_sha256: str


# Pinned independently from Run 6's closed owner receipt and X2's measured hand-back.
_SOURCE = _Source(
    Path("C:/work/S2S_codex_work/runs/x2_run6_attempt.json"),
    run6.ROOT / "runs/m1_cs4/d1/20261130T202437Z-d2037d/base.hsc",
    "2c819138-3d9a-48ff-86b8-7f84ee3493bf",
    "20261130T202437Z-d2037d",
    "7eeda86b51312ef9641214b42dc6c658af2a8d6c21d7183d8a838638616dc7f7",
    717733,
    "4d9490d2532ce16b8072b22c61547342485a0077c0cf030aaaf4791e45defc45",
    "e8a0f589f83b27f04d639d877c2144d3645e2fde7abe05556a1b59d8fb489d4f",
)


@dataclass(frozen=True)
class FirstE1Pin:
    """The future reviewed request must freeze all six fields independently of the file."""

    path: str
    device: int
    file_id: int
    size: int
    mtime_ns: int
    sha256: str


@dataclass(frozen=True)
class FirstE1StudyRegistration:
    """Identity of the original C0, frozen independently before the UUID is issued."""

    c0_run_id: str
    directory: tuple[int, int]
    inputs_directory: tuple[int, int]


# X61's original C0 and both NTFS directory identities were independently checked.
_REGISTERED_STUDY = FirstE1StudyRegistration(
    "20261130T211808Z-4b1eff",
    (13593669011864399128, 7881299348800600),
    (13593669011864399128, 5910974511826164),
)


def _destination():
    return safe(STUDY / "inputs" / FILENAME)


def _directory_id(path):
    st = safe(path).stat()
    require(path.is_dir(), f"missing first-E1 directory: {path}")
    return {"device": st.st_dev, "file_id": st.st_ino}


def _study(folder, *, fresh, expected_id=None):
    require(
        safe(folder.path) == STUDY and folder.run_name == STUDY.name,
        "the first-E1 attestation belongs to a different study",
    )
    manifest = folder.read_manifest()
    require(
        isinstance(manifest, dict)
        and manifest.get("run_name") == STUDY.name
        and isinstance(manifest.get("invocations"), list)
        and manifest["invocations"]
        and (not fresh or len(manifest["invocations"]) == 1),
        "the dedicated first-E1 study requires its single original C0 invocation",
    )
    run_id = manifest["invocations"][0].get("run_id")
    require(
        isinstance(run_id, str)
        and re.fullmatch(r"[a-zA-Z0-9_-]+", run_id)
        and (folder.run_id is None or folder.run_id == run_id),
        "the first-E1 C0 invocation differs",
    )
    entry = single_invocation(manifest, run_id)
    require(
        entry.get("base_case_id") == expected_id,
        "the original C0 base claim differs or a first-E1 attestation was already issued",
    )
    if fresh:
        require(
            not any(k in entry for k in ("ended", "m2", "search_id"))
            and not safe(STUDY / "search").exists()
            and not safe(STUDY / "m2_work").exists(),
            "the first-E1 attestation requires an unused C0 invocation and an empty ledger",
        )
    directory = _directory_id(STUDY)
    inputs = _directory_id(STUDY / "inputs")
    require(
        _REGISTERED_STUDY
        == FirstE1StudyRegistration(
            run_id,
            (directory["device"], directory["file_id"]),
            (inputs["device"], inputs["file_id"]),
        ),
        "the first-E1 study or invocation differs from the independent C0 registration",
    )
    return {
        "path": str(STUDY),
        "directory": directory,
        "inputs_directory": inputs,
        "c0_run_id": run_id,
    }


@contextmanager
def _producer():
    # The audit accepts no source selectors. Keep the registered claim, saved producer
    # and manifest locked while constructing, validating or using the binding.
    from .m2_driver import read_accepted_run6

    source = _SOURCE
    with ExitStack() as locks:
        claim = json.load(locks.enter_context(stable_reader(source.claim)))
        require(
            isinstance(claim, dict)
            and claim.get("run") == 6
            and claim.get("registration_uuid") == source.registration_uuid
            and claim.get("d1_run_id") == source.d1_run_id,
            "the first-E1 Run 6 registration differs",
        )
        saved = locks.enter_context(stable_reader(source.producer))
        manifest = locks.enter_context(
            stable_reader(source.producer.with_name("spec_manifest.json"))
        )
        base = read_accepted_run6()
        identity = run6.identity(saved)
        require(
            isinstance(base.profile, run6.Run6Profile)
            and base.path == source.producer
            and base.record.get("run_id") == source.d1_run_id
            and identity == dict(base.profile.base_identity)
            and identity["sha256"] == base.sha256 == source.base_sha256
            and identity["size"] == base.size == source.size
            and base.manifest.get("manifest_sha256") == source.manifest_sha256
            and signature(manifest)[0] == source.manifest_file_sha256,
            "the first-E1 Run 6 producer or gated manifest differs",
        )
        yield base


def _record(study, base_case_id):
    from .m2_driver import BaseBinding

    require(
        isinstance(base_case_id, str) and base_case_id.startswith(PREFIX),
        "invalid first-E1-only base ID",
    )
    raw = base_case_id.removeprefix(PREFIX)
    try:
        identifier = UUID(raw)
    except ValueError as exc:
        raise MissingSource("invalid first-E1-only UUID") from exc
    require(
        identifier.version == 4
        and str(identifier) == raw
        and raw != _SOURCE.registration_uuid,
        "the first-E1-only UUID must be independent of the Run 6 registration",
    )
    binding = BaseBinding(
        base_case_id, _SOURCE.d1_run_id, _SOURCE.base_sha256, _SOURCE.manifest_sha256
    )
    record = {
        "version": 1,
        "purpose": "first-e1",
        "study": study,
        "binding": asdict(binding),
        "run6_registration_uuid": _SOURCE.registration_uuid,
        "saved_producer": str(_SOURCE.producer),
        "saved_size": _SOURCE.size,
        "manifest_file_sha256": _SOURCE.manifest_file_sha256,
    }
    return binding, (json.dumps(record, indent=2, sort_keys=True) + "\n").encode(
        "utf-8"
    )


def _pin(path, stream):
    stream.seek(0)
    return FirstE1Pin(str(path), **run6.identity(stream))


def write_first_e1_attestation() -> FirstE1Pin:
    """Issue exactly one file in the already prepared C0 study. Never starts E1 or HYSYS."""
    require(
        _REGISTERED_STUDY is not None,
        "the original first-E1 C0 and inputs directory must be independently registered",
    )
    path = _destination()
    require(safe(STUDY).is_dir(), "prepare the dedicated first-E1 C0 study first")
    folder = OwnedFolder(STUDY.parent, STUDY.name)
    with folder.manifest_transaction(), _producer():
        require(not path.exists(), "first-E1 attestation already exists")
        study = _study(folder, fresh=True)
        binding, data = _record(study, PREFIX + str(uuid4()))
        partial = safe(path.with_name(f".first-e1-{uuid4()}.partial"))
        # A crash before publication leaves at most a unique unpublished partial.
        # Close the writer before freezing the final NTFS last-write time.
        with partial.open("xb") as output:
            created = os.fstat(output.fileno())
            output.write(data)
            output.flush()
            os.fsync(output.fileno())
        with stable_reader(partial, rename=True) as held:
            require(
                os.path.samestat(created, os.fstat(held.fileno()))
                and held.read() == data
                and _study(folder, fresh=True) == study,
                "first-E1 publication changed before its exclusive rename",
            )
            pin = _pin(path, held)
            rename_open_file(
                held, path
            )  # No replacement, including a racing final path.
            require(
                os.path.samestat(os.fstat(held.fileno()), safe(path).stat()),
                "first-E1 attestation moved at publication",
            )
            # Use the existing C0 base claim so losing this file cannot mint another
            # ID. A crash between publication and this atomic update leaves an
            # unclaimed file: no return, overwrite, or first-E1 dispatch is possible.
            manifest = folder.read_manifest()
            single_invocation(manifest, study["c0_run_id"])["base_case_id"] = (
                binding.base_case_id
            )
            write_json_atomic(folder.manifest_path, manifest)
            return pin


@contextmanager
def registered_binding(pin, folder, *, fresh):
    """Hold the physical attestation. The caller authenticates its historical producer."""
    path = _destination()
    require(
        type(pin) is FirstE1Pin and pin.path == str(path),
        "missing or misplaced first-E1 request pin",
    )
    with stable_reader(path) as held:
        require(
            _pin(path, held) == pin,
            "the first-E1 request file identity or hash changed",
        )
        held.seek(0)
        data = held.read()
        payload = json.loads(data)
        require(
            isinstance(payload, dict) and isinstance(payload.get("binding"), dict),
            "malformed first-E1 attestation",
        )
        base_case_id = payload["binding"].get("base_case_id")
        binding, expected = _record(
            _study(folder, fresh=fresh, expected_id=base_case_id), base_case_id
        )
        require(
            data == expected,
            "first-E1 attestation differs from its producer, purpose or study",
        )
        yield binding


@contextmanager
def _registered(pin, folder, *, fresh):
    with _producer() as base, registered_binding(pin, folder, fresh=fresh) as binding:
        yield binding, base


def read_first_e1_attestation(pin: FirstE1Pin):
    """Re-audit the original Run 6 producer and return its pinned, study-specific binding."""
    with _registered(pin, OwnedFolder(STUDY.parent, STUDY.name), fresh=False) as (
        binding,
        _,
    ):
        return binding


def _reserved_id(value):
    return isinstance(value, str) and value.casefold().startswith(PREFIX)


def _copied_authority(folder):
    path = safe(folder.path / "inputs" / FILENAME)
    if not path.is_file():
        return False
    with stable_reader(path) as source:
        try:
            payload = json.load(source)
        except (ValueError, RecursionError):
            return False
    return (
        isinstance(payload, dict)
        and payload.get("purpose") == "first-e1"
        and isinstance(payload.get("binding"), dict)
        and _reserved_id(payload["binding"].get("base_case_id"))
    )


def check_scope(purpose, phys, folder):
    if folder is None:
        require(
            getattr(phys, "first_e1_pin", None) is None
            and getattr(phys, "first_e1_point", None) is None
            and not _reserved_id(
                getattr(getattr(phys, "binding", None), "base_case_id", None)
            ),
            "first-E1-only authority requires its dedicated C0",
        )
        return False  # Historical plan qualification can precede C0 construction.
    # The ordinary path also refuses a copied attestation with a different binding.
    applicable = (
        folder.path == STUDY
        or phys.first_e1_pin is not None
        or getattr(phys, "first_e1_point", None) is not None
        or _reserved_id(getattr(phys.binding, "base_case_id", None))
        or _copied_authority(folder)
    )
    if applicable:
        require(
            purpose == "first-e1"
            and folder.path == STUDY
            and _reserved_id(getattr(phys.binding, "base_case_id", None))
            and type(phys.first_e1_pin) is FirstE1Pin,
            "first-E1-only authority requires its dedicated study, request pin and first-e1 purpose",
        )
    return applicable


class _PaidStudy(OwnedFolder):
    """This thread already holds the ordinary C0 manifest transaction."""

    @contextmanager
    def manifest_transaction(self):
        require(self.owner is current_thread(), "the first-E1 C0 lease has expired")
        yield


@contextmanager
def paid_manifest(folder, scoped):
    if not scoped:
        yield folder
        return
    if isinstance(folder, _PaidStudy):
        with folder.manifest_transaction():
            yield folder
        return
    # Hold the same OS lock used by every ordinary C0 begin, through accounting.
    # Only this private thread-bound view reuses it for its nested status writes.
    with folder.manifest_transaction():
        held = _PaidStudy(folder.path.parent, folder.run_name)
        held.run_id = folder.run_id
        for name in ("evidence", "account"):
            if hasattr(folder, name):
                setattr(held, name, getattr(folder, name))
        held.owner = current_thread()
        try:
            yield held
        finally:
            held.owner = None


@contextmanager
def dispatch_guard(purpose, base, phys, folder):
    if not check_scope(purpose, phys, folder):
        yield base, folder
        return
    with (
        paid_manifest(folder, True) as held,
        _registered(phys.first_e1_pin, held, fresh=True) as (binding, audited),
    ):
        require(
            phys.binding == binding
            and isinstance(base.profile, run6.Run6Profile)
            and base.path == audited.path
            and base.sha256 == audited.sha256
            and base.size == audited.size
            and base.record.get("run_id") == binding.d1_run_id
            and base.manifest.get("manifest_sha256") == binding.manifest_sha256
            and dict(base.profile.base_identity) == dict(audited.profile.base_identity),
            "first-E1 supplied binding or producer differs from the registered attestation",
        )
        yield audited, held
