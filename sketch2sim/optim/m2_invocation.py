"""Custody of files and C0 invocation updates for the two cs4 M2 purposes."""

from __future__ import annotations

import hashlib
import json
import os
import re
import stat
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path

from .evaluator import EvaluatorError, _Lock
from .run_folder import RunFolder, rename_open_file, write_json_atomic


class MissingSource(ValueError):
    """Required physical input, custody or recorded evidence is absent or inconsistent."""


def require(ok, detail):
    if not ok:
        raise MissingSource(detail)


def safe(path: Path) -> Path:
    path = path.absolute()
    require(
        path.resolve() == path and ".." not in path.parts, f"redirected path: {path}"
    )
    for part in (path, *path.parents):
        try:
            meta = part.lstat()
        except FileNotFoundError:
            continue
        require(
            not stat.S_ISLNK(meta.st_mode)
            and not (
                getattr(meta, "st_file_attributes", 0)
                & stat.FILE_ATTRIBUTE_REPARSE_POINT
            ),
            f"reparse point: {part}",
        )
        if stat.S_ISREG(meta.st_mode):
            require(meta.st_nlink == 1, f"aliased file: {part}")
    return path


@contextmanager
def stable_reader(path: Path, *, rename=False):
    """Deny write and replacement throughout a Windows pathname consumer such as G1.Open."""
    path = safe(path)
    registered_record = path.name.casefold() == "probe16_cs4_oracle.json" and (
        (path.parent.name in ("run3", "run4") and path.parent.parent.name == "m1_cs4")
        or re.fullmatch(r"x2_run[34]_[0-9]{8}T[0-9]{9}", path.parent.name) is not None
    )
    require(
        registered_record
        or path.name.casefold()
        not in {
            ".env",
            "probe11_cs4_oracle.hsc",
            "probe16_cs4_oracle.hsc",
            "probe11_cs4_oracle.json",
            "probe16_cs4_oracle.json",
        },
        "M2 cannot open a protected original",
    )
    if os.name != "nt":
        raise MissingSource("Windows share-read is required for D1 file custody")
    import _winapi
    import msvcrt

    handle = _winapi.CreateFile(
        str(path),
        _winapi.GENERIC_READ | (0x10000 if rename else 0),
        1,
        0,
        _winapi.OPEN_EXISTING,
        0,
        0,
    )
    try:
        fd = msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY)
    except BaseException:
        _winapi.CloseHandle(handle)
        raise
    with os.fdopen(fd, "rb") as stream:
        require(
            os.path.samestat(os.fstat(fd), safe(path).stat()),
            f"changed identity: {path}",
        )
        yield stream


def checked_bytes(path, digest):
    with stable_reader(path) as stream:
        data = stream.read()
    require(hashlib.sha256(data).hexdigest() == digest, f"changed {path.name}")
    return data


def signature(stream):
    return hashlib.file_digest(stream, "sha256").hexdigest(), os.fstat(
        stream.fileno()
    ).st_size


def atomic_copy(base, dest):
    """Leave an interrupted partial under a unique name; only verified bytes get the final name."""
    path = safe(dest)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        with stable_reader(path) as stream:
            require(
                signature(stream) == (base.sha256, base.size),
                "changed prior M2 working copy",
            )
        return
    with (
        stable_reader(base.path) as src,
        tempfile.NamedTemporaryFile(
            dir=path.parent, prefix=".base-", suffix=".partial", delete=False
        ) as out,
    ):
        partial = Path(out.name)
        copied = hashlib.sha256()
        count = 0
        while block := src.read(1024 * 1024):
            copied.update(block)
            count += out.write(block)
        out.flush()
        os.fsync(out.fileno())
    require(
        (copied.hexdigest(), count) == (base.sha256, base.size),
        "disposable base differs from accepted SHA-256 or size",
    )
    with stable_reader(partial, rename=True) as stream:
        require(
            signature(stream) == (base.sha256, base.size),
            "closed working copy digest changed",
        )
        rename_open_file(stream, safe(path))


def safe_tree(folder: Path):
    safe(folder)
    if folder.is_dir():
        for parent, dirs, files in os.walk(folder, followlinks=False):
            for name in dirs + files:
                safe(Path(parent) / name)


def single_invocation(manifest, run_id):
    require(
        isinstance(manifest, dict)
        and isinstance(manifest.get("invocations"), list)
        and isinstance(manifest.get("inputs"), dict),
        "missing or malformed C0 manifest",
    )
    entries = manifest["invocations"]
    require(
        all(isinstance(r, dict) and isinstance(r.get("run_id"), str) for r in entries),
        "malformed C0 invocation",
    )
    ids = [r["run_id"] for r in entries]
    require(
        len(set(ids)) == len(ids) and ids.count(run_id) == 1,
        "missing or duplicate C0 invocation",
    )
    return entries[ids.index(run_id)]


@contextmanager
def locked(path, *, wait=False):
    until = time.monotonic() + (10 if wait else 0)
    while True:
        try:
            lock = _Lock(safe(path))
            break
        except EvaluatorError as exc:
            if time.monotonic() >= until:
                raise MissingSource(f"another owner holds {path.name}") from exc
            time.sleep(0.02)
    try:
        yield
    finally:
        lock.release()


class OwnedFolder(RunFolder):
    """C0-compatible port. Status writes re-read the shared manifest under a process lock."""

    def read_manifest(self):
        data = json.loads(self._manifest_bytes().decode("utf-8"))
        require(
            isinstance(data, dict)
            and data.get("run_name") == self.run_name
            and isinstance(data.get("inputs"), dict)
            and isinstance(data.get("invocations"), list),
            "C0 root identity or manifest metadata is malformed",
        )
        for entry in data["invocations"]:
            require(
                isinstance(entry, dict)
                and isinstance(entry.get("started_at"), str)
                and isinstance(entry.get("loader_version"), str)
                and isinstance(entry.get("workbook_sha256"), str)
                and re.fullmatch(r"[0-9a-f]{64}", entry["workbook_sha256"]),
                "malformed C0 invocation metadata",
            )
        return data

    def update_invocation(self, **fields):
        with self.manifest_transaction():
            current = self.read_manifest()
            selected = single_invocation(current, self.run_id)
            selected.update(fields)
            write_json_atomic(self.manifest_path, current)


@contextmanager
def own_invocation(folder):
    require(type(folder) is RunFolder, "M2 requires the C0 RunFolder")
    require(
        isinstance(folder.run_id, str)
        and re.fullmatch(r"[a-zA-Z0-9_-]+", folder.run_id),
        "invalid C0 invocation path component",
    )
    require(
        folder.path.name == folder.run_name and safe(folder.path).is_dir(),
        "invalid C0 root",
    )
    trusted = OwnedFolder(folder.path.parent, folder.run_name)
    trusted.run_id = folder.run_id
    for leaf in (
        trusted.manifest_path,
        trusted.manifest_path.with_suffix(".json.tmp"),
        trusted.settings_path,
        trusted.settings_history,
        trusted.workbook_copy,
    ):
        safe(leaf)
    safe_tree(trusted.settings_history)
    entry = single_invocation(trusted.read_manifest(), trusted.run_id)
    require(not entry.get("ended"), "C0 invocation already ended")
    with locked(trusted.path / (".m2-owner-" + trusted.run_id + ".lock")):
        current = single_invocation(trusted.read_manifest(), trusted.run_id)
        require(not current.get("ended"), "C0 invocation already ended")
        yield trusted


def row_sha(row):
    from .spec_manifest import canonical_json

    return hashlib.sha256(canonical_json(dict(row))).hexdigest()


def register_attribution(base):
    """The admitted case selects the register pathname and its exact byte digest."""
    return {
        "modelling_register_path": str(base.profile.register),
        "modelling_register_sha256": base.inputs["register"],
    }


def has_m2_claim(entry):
    """A C0 with any M2 attribution has already claimed this invocation."""
    return any(
        key in entry
        for key in (
            "m2",
            "search_id",
            "modelling_register_path",
            "modelling_register_sha256",
        )
    )


def match_register(entry, base, version, *, new_account=False, row=None):
    """Authenticate an existing full-study C0 and the E2 row it produced."""
    from .evaluator import EVALUATION_CODE_VERSION
    from .metrics_engine import FULL_STUDY_VERSION, SCOPED_VERSION

    if version in (EVALUATION_CODE_VERSION, SCOPED_VERSION):
        # Previous versions did not bind a modelling register into their E2
        # configuration or breakdown. Their producing identities are checked
        # in match_attestation and verified_invocation_settings.
        return
    require(
        version == FULL_STUDY_VERSION, "unsupported M2 register attribution version"
    )
    expected = register_attribution(base)
    require(
        all(entry.get(key, value) == value for key, value in expected.items()),
        "C0 modelling register conflicts with the admitted source",
    )
    if new_account and not has_m2_claim(entry):
        return  # C0 has reserved the invocation; no M2 account has been written.
    receipt = entry.get("m2")
    require(
        isinstance(receipt, dict)
        and all(receipt.get(key) == value for key, value in expected.items()),
        "the producing C0 modelling register path or SHA-256 differs from the admitted source",
    )
    if row is not None:
        breakdown = row.get("e2_breakdown")
        if row.get("gate", {}).get("status") == "ok" or breakdown is not None:
            require(
                isinstance(breakdown, dict)
                and breakdown.get("modelling_register_sha256")
                == expected["modelling_register_sha256"],
                "the E2 row modelling register differs from its producing C0 and admitted source",
            )


def match_attestation(entry, base, binding, identity, evidence, *, row=None):
    receipt = entry.get("m2")
    require(
        all(
            entry.get(k, v) == v
            for k, v in (
                ("base_case_id", binding.base_case_id),
                ("search_id", identity.search_id),
                ("manifest_sha256", identity.manifest_sha256),
            )
        ),
        "producing C0 base or search attribution conflicts",
    )
    require(
        isinstance(receipt, dict)
        and receipt.get("evidence") == evidence
        and receipt.get("d1_run_id") == base.record["run_id"]
        and receipt.get("base_sha256") == base.sha256
        and receipt.get("base_case_id") == binding.base_case_id
        and receipt.get("manifest_sha256") == identity.manifest_sha256
        and receipt.get("search_id") == identity.search_id
        and receipt.get("variables_sha256") == identity.variables_sha256,
        "the producing C0 invocation has no matching D1 base and search receipt",
    )
    match_register(entry, base, identity.evaluation_code_version, row=row)
    return receipt


def verify_history(
    folder,
    ledger,
    base,
    binding,
    identity,
    variables,
    settings,
    evidence,
    *,
    publishing=False,
    recovering=False,
    terminal_sources=None,
):
    from .engine.config import optimizer_settings
    from .engine.loop import inspect_search_history
    from .engine.record import CONFIG_JSON, SCREENING_JSON, SEARCH_JSON, SearchRecord
    from .engine.space import SearchSpec
    from .evaluator import SEARCH_ORIGINS, search_identity
    from .search_evidence import verified_invocation_settings
    from .variables import load_variables

    root = ledger.folder
    safe_tree(root)
    record = SearchRecord(root)
    archived = safe(root / "variables.json")
    metadata = any(
        (root / name).exists() for name in (SEARCH_JSON, CONFIG_JSON, SCREENING_JSON)
    )
    tail = False
    if ledger.path.exists():
        with stable_reader(ledger.path) as stream:
            if stream.seek(0, os.SEEK_END):
                stream.seek(-1, os.SEEK_END)
                tail = stream.read(1) != b"\n"
    if ledger.rows or tail or metadata:
        require(
            archived.is_file(),
            "the search history is missing its original answered variables",
        )
    if archived.is_file():
        stored = load_variables(archived)
        require(
            search_identity(identity.manifest_sha256, stored, settings) == identity,
            "the stored answered variables differ from this search",
        )
    manifest = folder.read_manifest()
    for row in ledger.rows:
        require(
            row.get("manifest_sha256") == identity.manifest_sha256
            and row.get("base_case_id") == binding.base_case_id,
            "the stored evaluation belongs to another base",
        )
        match_attestation(
            single_invocation(manifest, row["run_id"]),
            base,
            binding,
            identity,
            evidence,
            row=row,
        )
    config_path = safe(root / CONFIG_JSON)
    config = json.loads(config_path.read_bytes()) if config_path.exists() else {}
    require(isinstance(config, dict), "invalid E3 optimizer configuration")
    digest = config.get("settings_sha256") or record.get("settings_sha256")
    snapshots = verified_invocation_settings(
        folder,
        ledger.rows,
        identity,
        current_run_id=folder.run_id,
        settings_digests=(() if digest is None else (digest,)),
        base_case_id=binding.base_case_id,
    )
    terminal = None
    if metadata:
        require(
            isinstance(record.get("search_id"), str)
            and record.get("search_id") == identity.search_id,
            "incomplete or foreign E3 search metadata",
        )
        historical = next(
            (x for x in snapshots.values() if x["sha256"] == digest), settings
        )
        if record.get("stop_rule") is not None:
            from .search_evidence import terminal_invocation_settings

            candidates = []
            paid = tuple(
                r["run_id"] for r in ledger.rows if r.get("origin") in SEARCH_ORIGINS
            )
            for run_id, prior in terminal_invocation_settings(
                folder,
                identity,
                binding.base_case_id,
                record.get("stop_rule"),
                paid_run_ids=paid,
                publishing_run_id=folder.run_id if publishing else None,
            ):
                entry = single_invocation(manifest, run_id)
                logged = match_attestation(entry, base, binding, identity, evidence)
                if logged.get("disposition") == "complete":
                    candidates.append(prior)
                    if terminal_sources is not None and optimizer_settings(
                        prior
                    ).stop_limits() == record.get("stop_limits"):
                        terminal_sources.append(run_id)
            running = single_invocation(manifest, folder.run_id).get("m2") or {}
            before = running.get("paid_before")
            if publishing or (
                recovering
                and type(before) is int
                and 0 <= before < len(paid)
                and all(owner == folder.run_id for owner in paid[before:])
                and running.get("disposition") == "measuring"
                and running.get("purpose") == "search"
                and running.get("search_id") == identity.search_id
            ):
                candidates.append(settings)
            compatible = [
                candidate
                for candidate in candidates
                if optimizer_settings(candidate).stop_limits()
                == record.get("stop_limits")
            ]
            require(
                bool(compatible),
                "no completed producer or owned recovery supports the historical E3 stop",
            )
            historical = compatible[0]
        terminal = inspect_search_history(
            record,
            SearchSpec.from_variables(variables),
            optimizer_settings(historical),
            base_case_id=binding.base_case_id,
            search_identity=identity,
            settings_sha256=historical["sha256"],
        )
    if tail and not ledger.rows:
        candidates = [
            e
            for e in manifest["invocations"]
            if isinstance(e.get("m2"), dict)
            and e["m2"].get("search_id") == identity.search_id
            and e["m2"].get("disposition") == "measuring"
        ]
        require(
            any(
                match_attestation(e, base, binding, identity, evidence)
                for e in candidates
            ),
            "a partial initial ledger has no authenticated producing invocation",
        )
    return terminal


def earlier_first(
    folder,
    base,
    binding,
    identity,
    evidence,
    compare,
    *,
    same_search,
    comparison_inputs,
):
    """Read and authenticate an independent first-purpose observation, including a sibling price search."""
    from .evaluator import Ledger, search_identity
    from .search_evidence import verified_invocation_settings
    from .settings import settings_sha256
    from .variables import load_variables

    manifest = folder.read_manifest()
    for entry in reversed(manifest["invocations"]):
        receipt = entry.get("m2") or {}
        if (
            receipt.get("purpose") != "first-e1"
            or receipt.get("disposition") != "complete"
            or receipt.get("base_sha256") != base.sha256
            or receipt.get("evidence") != evidence
            or receipt.get("variables_sha256") != identity.variables_sha256
            or receipt.get("comparison_inputs_sha256") != comparison_inputs
        ):
            continue
        search_id = receipt.get("search_id")
        if same_search and search_id != identity.search_id:
            continue
        require(
            isinstance(search_id, str) and re.fullmatch(r"[0-9a-f]{64}", search_id),
            "invalid prior first search id",
        )
        root = folder.path / "search" / search_id
        safe_tree(root)
        digest = entry["settings_sha256"]
        require(
            isinstance(digest, str) and re.fullmatch(r"[0-9a-f]{64}", digest),
            "invalid prior first settings digest",
        )
        safe(folder.state_path(digest))
        settings = folder.read_state(digest)
        require(
            isinstance(settings, dict) and settings_sha256(settings) == digest,
            "invalid prior first settings",
        )
        stored = load_variables(safe(root / "variables.json"))
        prior = search_identity(identity.manifest_sha256, stored, settings)
        require(
            prior.search_id == search_id
            and prior.variables_sha256
            == identity.variables_sha256
            == receipt["variables_sha256"],
            "substituted first-purpose variables, domain or settings",
        )
        match_attestation(entry, base, binding, prior, evidence)
        row = Ledger(root).row(receipt["first_eval_id"])
        require(
            row is not None
            and row.get("origin") == "base"
            and row.get("gate", {}).get("status") == "ok"
            and row_sha(row) == receipt.get("first_row_sha256")
            and row.get("manifest_sha256") == base.manifest["manifest_sha256"]
            and row.get("base_case_id") == binding.base_case_id
            and row.get("run_id") == receipt.get("first_producer")
            and receipt.get("regression", {}).get("complete") is True
            and entry.get("ended")
            and receipt["regression"].get("rows"),
            "incomplete or substituted first-E1 observation or regression",
        )
        producer = single_invocation(manifest, row["run_id"])
        source = match_attestation(producer, base, binding, prior, evidence, row=row)
        require(
            source.get("purpose") == "first-e1"
            and source.get("first_row_sha256") == row_sha(row),
            "the base row did not originate at first E1",
        )
        sources = verified_invocation_settings(
            folder,
            [row],
            prior,
            current_run_id=entry["run_id"],
            base_case_id=binding.base_case_id,
        )
        checked = compare(row, sources[row["run_id"]])
        require(
            checked == receipt["regression"]
            and checked["complete"]
            and not checked["d1_differences"],
            "the prior first-E1 regression does not reproduce from its row and accepted D1 base",
        )
        return {
            "run_id": entry["run_id"],
            "producer": row["run_id"],
            "search_id": search_id,
            "eval_id": row["eval_id"],
            "row_sha256": row_sha(row),
        }
    return None
