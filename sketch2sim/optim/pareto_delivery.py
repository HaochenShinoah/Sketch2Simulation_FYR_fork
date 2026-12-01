"""F1 delivers a verified front and its cases without opening a simulator.

A16d and MANIFEST_SCHEMAS §8 name a case by the *search* row whose cold
verification saved it. Economics come from the reporting-tolerance row.
Only F1/F2 presentation settings can change on a weight-only rerender.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import shutil
import stat
import tempfile
import warnings
from collections.abc import Callable, Mapping, Sequence
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from sketch2sim.optim import economics, metrics, pareto_verification
from sketch2sim.optim.engine.feasibility import measured_scaled_slack
from sketch2sim.optim.engine.record import SearchRecord
from sketch2sim.optim.evaluator import (
    LEDGER_NAME,
    SEARCH_ORIGINS,
    EvaluatorError,
    Ledger,
    SearchIdentity,
    _Lock,
)
from sketch2sim.optim.pareto_verification import (
    PRESENTATION_METRICS,
    PROCESS_OBJECTIVES,
    VerificationResult,
    VerifiedPoint,
)
from sketch2sim.optim.run_folder import sha256_file
from sketch2sim.optim.search_evidence import SearchEvidenceError
from sketch2sim.optim.settings import settings_identity_sha256, settings_sha256
from sketch2sim.optim.settings.loader import canonical_json

_INDEX = "pareto_front.json"
_RECOMMENDED = "recommended.hsc"
_OUTPUTS = ("pareto", _RECOMMENDED, _INDEX)
_PENDING = ".pareto-delivery-pending"
_OWNER_LOCK = ".pareto-delivery.lock"
_POINT_FILE = re.compile(r"point_([1-9][0-9]*)\.(json|hsc)\Z")
_HEX = re.compile(r"[0-9a-f]{64}\Z")


class DeliveryError(ValueError):
    """The delivery inputs or existing output cannot identify a consistent front."""


@dataclass(frozen=True)
class FrontDelivery:
    """The complete nominal presentation. Every identifier is a search subject ID."""

    search_id: str
    base_case_id: str
    points: tuple[dict[str, Any], ...]
    selection: dict[str, Any]
    files_sha256: dict[str, str]
    verification_sha256: str
    observed_cases_sha256: dict[str, str]
    verification: VerificationResult = field(repr=False, compare=False)

    @property
    def recommended_ids(self) -> tuple[int, ...]:
        return tuple(self.selection["recommended_ids"])

    @property
    def tac_minimal_ids(self) -> tuple[int, ...]:
        return tuple(self.selection["tac_minimal_ids"])

    def as_json(self) -> dict[str, Any]:
        return {
            "search_id": self.search_id,
            "base_case_id": self.base_case_id,
            "points": list(self.points),
            "selection": self.selection,
            "files_sha256": self.files_sha256,
            "verification_sha256": self.verification_sha256,
            "observed_cases_sha256": self.observed_cases_sha256,
        }


def _json(data: Any) -> bytes:
    return (
        json.dumps(data, ensure_ascii=True, sort_keys=True, allow_nan=False, indent=2)
        + "\n"
    ).encode()


def _read(path: Path) -> dict:
    try:
        data = json.loads(path.read_bytes())
        if not isinstance(data, dict):
            raise ValueError("expected one object")
        return data
    except (ValueError, OSError) as error:
        raise DeliveryError(f"cannot read {path}: {error}") from error


def _exists(path: Path) -> bool:
    return os.path.lexists(path)


def _ordinary(path: Path, *, folder: bool = False) -> None:
    """Refuse redirects before reading, copying or retiring run-owned evidence."""
    info = path.lstat()
    reparse = getattr(info, "st_file_attributes", 0) & getattr(
        stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0
    )
    kind = stat.S_ISDIR(info.st_mode) if folder else stat.S_ISREG(info.st_mode)
    if reparse or not kind or (not folder and info.st_nlink != 1):
        raise DeliveryError(
            f"{path} must be an ordinary unlinked {'directory' if folder else 'file'}"
        )


def _sync_bytes(path: Path, data: bytes) -> None:
    with path.open("xb") as dst:
        dst.write(data)
        dst.flush()
        os.fsync(dst.fileno())


def _copy_case(source: Path, target: Path) -> str:
    """Copy bytes from one verified save. Check its identity and stability across the copy."""
    _ordinary(source)
    digest = hashlib.sha256()
    with source.open("rb") as src, target.open("xb") as dst:
        before = os.fstat(src.fileno())
        entry = source.lstat()
        if (
            not stat.S_ISREG(entry.st_mode)
            or not os.path.samestat(before, entry)
            or before.st_nlink != 1
            or getattr(entry, "st_file_attributes", 0)
            & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
        ):
            raise DeliveryError(f"verified case {source} changed before its first read")
        for block in iter(lambda: src.read(1024 * 1024), b""):
            digest.update(block)
            dst.write(block)
        dst.flush()
        os.fsync(dst.fileno())
        after = os.fstat(src.fileno())
    _ordinary(source)
    current = source.stat()

    def observed(s: os.stat_result) -> tuple:
        return s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns

    if (
        not before.st_size
        or observed(before) != observed(after)
        or observed(after) != observed(current)
    ):
        raise DeliveryError(
            f"verified case {source} was empty or changed while being copied"
        )
    return digest.hexdigest()


def _check_sources(folder: Path, result: VerificationResult, settings: dict) -> None:
    _ordinary(folder / "search.json")
    stored = SearchRecord(folder).data
    if (
        not isinstance(result.search_id, str)
        or not _HEX.fullmatch(result.search_id)
        or stored.get("search_id") != result.search_id
    ):
        raise DeliveryError("the verification belongs to a different search")
    identity = result.identity
    keys = (
        "manifest_sha256",
        "settings_identity_sha256",
        "variables_sha256",
        "evaluation_code_version",
    )
    present = {key: stored[key] for key in keys if key in stored}
    if identity is not None:
        if (
            not isinstance(identity, SearchIdentity)
            or identity.search_id != result.search_id
        ):
            raise DeliveryError(
                "the verification's authenticated A11b sources do not match its search"
            )
        parts = identity.as_dict()
        if present and present != parts:
            raise DeliveryError(
                "the persisted source identity differs from the producing search"
            )
    else:
        if (
            len(present) != len(keys)
            or hashlib.sha256(canonical_json(present)).hexdigest() != result.search_id
        ):
            raise DeliveryError(
                "the verified search lacks authenticated A11b source evidence"
            )
        parts = present
    if folder.parent.name.casefold() == "search" and folder.name != result.search_id:
        raise DeliveryError("search folder and search identity differ")
    if (
        settings.get("sha256") != settings_sha256(settings)
        or settings_identity_sha256(settings) != parts["settings_identity_sha256"]
    ):
        raise DeliveryError(
            "the frozen settings or their A11b identity differ from the producing search"
        )
    if _exists(folder / LEDGER_NAME) or result.rows:
        _ordinary(folder / LEDGER_NAME)
        ledger = Ledger(folder)
        with ledger.path.open("rb") as stream:
            if stream.seek(0, os.SEEK_END):
                stream.seek(-1, os.SEEK_END)
                if stream.read(1) != b"\n":
                    raise DeliveryError(
                        "the evaluation ledger has a truncated last row"
                    )
        if _json(ledger.rows) != _json(result.rows):
            raise DeliveryError("the durable ledger changed after F1 verification")
    by_id = {row["eval_id"]: row for row in result.rows}
    if len(by_id) != len(result.rows) or any(
        row.get("base_case_id") != result.base_case_id
        or row.get("manifest_sha256") != parts["manifest_sha256"]
        for row in result.rows
    ):
        raise DeliveryError("the verified ledger does not establish one producing base")
    if result.front and (
        not result.phase1_complete or result.status != "verified_front"
    ):
        raise DeliveryError(
            "verified front members require a completed F1 verification"
        )
    ids = set()
    for point in result.front:
        subject, verify = point.subject, point.verify
        index = subject.get("eval_id")
        if (
            type(index) is not int
            or index < 1
            or index in ids
            or subject.get("origin") not in SEARCH_ORIGINS
            or subject.get("tolerances") != "search"
            or subject.get("gate", {}).get("status") != "ok"
            or verify.get("origin") != "verify"
            or type(verify.get("eval_id")) is not int
            or verify["eval_id"] <= index
            or verify.get("tolerances") != "reporting"
            or type(verify.get("verifies")) is not int
            or verify.get("verifies") != index
            or verify.get("x") != subject.get("x")
            or verify.get("gate", {}).get("status") != "ok"
            or _json(subject) != _json(by_id.get(index))
            or _json(verify) != _json(by_id.get(verify.get("eval_id")))
        ):
            raise DeliveryError(
                f"front subject {index!r} has no matching search/verify evidence"
            )
        scaled = verify["gate"].get("scaled_slacks")
        if not isinstance(scaled, dict) or set(scaled) != set(result.epsilon_g):
            raise DeliveryError(
                f"verified subject {index} has incomplete constraint calibration"
            )
        limits = set()
        for name, width in result.epsilon_g.items():
            value = measured_scaled_slack(verify, name)
            if value is None:
                raise DeliveryError(
                    f"subject {index} has inconsistent signed and scaled slack for {name}"
                )
            width = metrics.finite(f"epsilon_g for {name}", width)
            raw = metrics.finite(
                f"subject {index} signed slack {name}", verify["gate"]["slacks"][name]
            )
            if width < 0 or value < -width or (width == 0 and raw < 0):
                raise DeliveryError(
                    f"subject {index} failed its verified slack tolerance for {name}"
                )
            if raw == 0 if width == 0 else abs(value) <= width:
                limits.add(name)
        if set(point.at_limit) != limits:
            raise DeliveryError(f"subject {index} has inconsistent at-limit evidence")
        ids.add(index)


def _point_economics(verified: Mapping, settings: dict) -> dict:
    index = verified["verifies"]
    values, breakdown = verified.get("metrics"), verified.get("e2_breakdown")
    if not isinstance(values, Mapping) or not isinstance(breakdown, Mapping):
        raise DeliveryError(
            f"subject {index} has no verified E2 metrics or cost breakdown"
        )
    try:
        return metrics.derived_columns(
            settings,
            capex_MUSD=values["capex_MUSD"],
            opex_MUSD_y=values["opex_MUSD_y"],
            capex_by_unit_MUSD=breakdown["capex_by_unit_MUSD"],
            prices_used=breakdown["prices_used"],
        ).as_json()
    except (KeyError, TypeError, ValueError, ArithmeticError) as error:
        raise DeliveryError(
            f"subject {index} has invalid verified E2 cost or price provenance: {error}"
        ) from error


def _minima(values: Mapping[int, Any]) -> list[int]:
    if not values:
        return []
    least = min(values.values())
    return sorted(index for index, value in values.items() if value == least)


def _quantity(settings: Mapping, path: tuple[str, ...], unit: str) -> float:
    value, observed = metrics.setting_value(settings, *path)
    if unit != observed:
        raise DeliveryError(f"{'.'.join(path)} requires {unit}, received {observed!r}")
    return metrics.finite(".".join(path), value)


def finance_sensitivities(
    delivery: FrontDelivery, settings: Mapping[str, Any]
) -> list[dict]:
    """F2's finance table from the verified CapEx/OpEx and current reporting settings.

    The settings projections must match the search that produced the observations.
    F1 does not use the sensitivity table, payback inputs or carbon-reference rows.
    """
    frozen = dict(settings)
    if frozen.get("sha256") != settings_sha256(frozen) or settings_identity_sha256(
        frozen
    ) != delivery.selection.get("settings_identity_sha256"):
        raise DeliveryError(
            "the frozen F2 economics are incompatible with the delivered front"
        )
    points = delivery.points
    if not points:
        return []
    sensitivity = frozen["economics"]["sensitivity"]
    if not isinstance(sensitivity, list):
        raise DeliveryError("the economic sensitivity rows must be a list")
    rows = []
    for entry in sensitivity:
        rate = metrics.finite("sensitivity.interest_rate", entry["interest_rate"])
        years = metrics.positive("sensitivity.n_life", entry["n_life"])
        if not 0 <= rate < 1 or not years.is_integer():
            raise DeliveryError(
                "C0 sensitivity rows require a rate in [0,1) and a positive whole plant life"
            )
        charge = economics.crf(rate, years)
        if not math.isclose(
            charge,
            metrics.finite("sensitivity.crf", entry["crf"]),
            rel_tol=metrics.CRF_REL_TOL,
        ):
            raise DeliveryError("the sensitivity CRF disagrees with its rate and life")
        rows.append(
            {
                "kind": "annualization",
                "label": entry["label"],
                "interest_rate": rate,
                "n_life": entry["n_life"],
                "capital_charge": charge,
            }
        )
    years = _quantity(frozen, ("economics", "n_payback"), "y")
    charge = economics.payback_charge(years)
    if not math.isclose(
        charge,
        _quantity(frozen, ("economics", "payback_charge"), "1/y"),
        rel_tol=metrics.CRF_REL_TOL,
    ):
        raise DeliveryError(
            "the payback charge disagrees with the workbook payback period"
        )
    rows.append(
        {
            "kind": "payback",
            "label": "Simple payback",
            "n_payback": years,
            "capital_charge": charge,
        }
    )
    for scenario in rows:
        costs = {
            p["eval_id"]: metrics.finite(
                "sensitivity TAC (MUSD/y)",
                p["metrics_verified"]["capex_MUSD"] * scenario["capital_charge"]
                + p["metrics_verified"]["opex_MUSD_y"],
            )
            for p in points
        }
        scenario["tac_minimal_ids"] = _minima(costs)
        scenario["tac_MUSD_y"] = {str(index): value for index, value in costs.items()}
    return rows


def _owned_generation(folder: Path, search_id: str) -> dict[str, str]:
    """Check the last delivered manifest before moving any of its artifacts."""
    index = folder / _INDEX
    pareto = folder / "pareto"
    if _exists(pareto):
        _ordinary(pareto, folder=True)
    if not _exists(index):
        if (_exists(pareto) and any(pareto.iterdir())) or _exists(
            folder / _RECOMMENDED
        ):
            raise DeliveryError(
                "existing front files have no producing index; preserving them"
            )
        return {}
    _ordinary(index)
    stored = _read(index)
    hashes = stored.get("files_sha256")
    if stored.get("search_id") != search_id or not isinstance(hashes, dict):
        raise DeliveryError(
            "the existing front does not identify this producing search"
        )
    actual = set()
    if _exists(pareto):
        actual.update("pareto/" + child.name for child in pareto.iterdir())
    if _exists(folder / _RECOMMENDED):
        actual.add(_RECOMMENDED)
    if set(hashes) != actual:
        raise DeliveryError(
            "the delivered file list differs from its index; preserving the existing files"
        )
    for name, digest in hashes.items():
        if name != _RECOMMENDED and (
            not name.startswith("pareto/") or not _POINT_FILE.fullmatch(name[7:])
        ):
            raise DeliveryError(f"unrecognized delivered artifact {name!r}")
        path = folder / name
        _ordinary(path)
        if (
            not isinstance(digest, str)
            or not _HEX.fullmatch(digest)
            or sha256_file(path) != digest
        ):
            raise DeliveryError(
                f"previously delivered {name} differs from its recorded bytes"
            )
    return hashes


def _safe_stage(stage: Path) -> dict:
    """Recognize only this publication journal and its narrowly owned filenames."""
    _ordinary(stage, folder=True)
    if {p.name for p in stage.iterdir()} != {"journal.json", "old", "new"}:
        raise DeliveryError(f"unrecognized pending delivery at {stage}")
    _ordinary(stage / "journal.json")
    journal = _read(stage / "journal.json")
    for generation in ("old", "new"):
        paths = journal.get(generation)
        if (
            not isinstance(paths, list)
            or len(set(paths)) != len(paths)
            or set(paths).difference(_OUTPUTS)
        ):
            raise DeliveryError("invalid pending front journal")
        directory = stage / generation
        _ordinary(directory, folder=True)
        for entry in directory.iterdir():
            if entry.name not in paths:
                raise DeliveryError(f"unexpected path in pending delivery: {entry}")
            _ordinary(entry, folder=entry.name == "pareto")
            if entry.name == "pareto":
                for point_file in entry.iterdir():
                    if not _POINT_FILE.fullmatch(point_file.name):
                        raise DeliveryError(f"unrecognized pending point {point_file}")
                    _ordinary(point_file)
    if _INDEX not in journal["new"] or "pareto" not in journal["new"]:
        raise DeliveryError("incomplete pending front declaration")
    return journal


def _recover(folder: Path) -> None:
    pending = folder / _PENDING
    if not _exists(pending):
        return
    journal = _safe_stage(pending)
    old, new = pending / "old", pending / "new"
    if _exists(new / _INDEX):
        # The new index is always installed last. Restore the old index last too.
        for name in _OUTPUTS:
            live = folder / name
            if name in journal["new"] and not _exists(new / name):
                _ordinary(live, folder=name == "pareto")
                os.replace(live, new / name)
            if _exists(old / name):
                if _exists(live):
                    raise DeliveryError(
                        f"unexpected live target while restoring {name}"
                    )
                os.replace(old / name, live)
    else:
        # The index rename committed the new generation, even if cleanup was interrupted.
        _ordinary(folder / _INDEX)
    # Once detached, backup disposal cannot leave a partially erased live journal.
    retired = Path(tempfile.mkdtemp(dir=folder, prefix=".pareto-retire-"))
    try:
        os.replace(pending, retired / "finished")
        shutil.rmtree(retired / "finished")
    finally:
        if retired.exists() and not any(retired.iterdir()):
            retired.rmdir()


def _install(folder: Path, stage: Path, confirm_source: Callable[[], None]) -> None:
    pending = folder / _PENDING
    old_names = [name for name in _OUTPUTS if _exists(folder / name)]
    new_names = [name for name in _OUTPUTS if _exists(stage / "new" / name)]
    _sync_bytes(stage / "journal.json", _json({"old": old_names, "new": new_names}))
    _safe_stage(stage)
    os.replace(stage, pending)
    try:
        # A visible index names only a completed generation.
        for name in reversed(old_names):
            os.replace(folder / name, pending / "old" / name)
        for name in new_names:
            if name == _INDEX:
                confirm_source()
            os.replace(pending / "new" / name, folder / name)
    finally:
        _recover(folder)


def _current_generation(folder: Path, result: VerificationResult) -> None:
    try:
        pareto_verification.assert_verification_current(folder, result)
    except (
        pareto_verification.VerificationError,
        SearchEvidenceError,
        OSError,
    ) as error:
        raise DeliveryError(
            f"the verified search generation changed or is incomplete: {error}"
        ) from error


def _generation_digest(result: VerificationResult) -> str:
    generation = result.generation
    if generation is None:
        raise DeliveryError("delivery needs a verified search generation")
    evidence = {
        "files": generation.files,
        "cases": generation.cases,
        "invocations": generation.invocations,
        "result_sha256": generation.result_sha256,
    }
    return hashlib.sha256(canonical_json(evidence)).hexdigest()


def _case_observations(
    folder: Path, result: VerificationResult, previous_hashes: dict
) -> dict[str, str]:
    """Preserve the first observed verify-case bytes even after a subject leaves the front."""
    index = folder / _INDEX
    previous = _read(index) if _exists(index) else {}
    if previous and previous.get("base_case_id") != result.base_case_id:
        raise DeliveryError("the previous delivery belongs to another base case")
    observed = previous.get("observed_cases_sha256", {})
    if not isinstance(observed, dict):
        raise DeliveryError("invalid prior verified-case observation table")
    observed = dict(observed)
    for name, digest in previous_hashes.items():
        # Older delivered fronts predate this table. Their matching cases already have a digest.
        if name.endswith(".hsc") and name.startswith("pareto/point_"):
            subject = name[len("pareto/point_") : -len(".hsc")]
            if observed.setdefault(subject, digest) != digest:
                raise DeliveryError(
                    "the prior case observation and delivered copy disagree"
                )
    assert result.generation is not None
    current = {str(subject): digest for subject, digest in result.generation.cases}
    if not set(observed) <= current.keys() or any(
        current[subject] != digest for subject, digest in observed.items()
    ):
        raise DeliveryError("a verified save changed since F1 first observed it")
    return current


def _stage_front(
    folder: Path,
    generation: Path,
    points: list[dict],
    selection: dict,
    result: VerificationResult,
    observations: dict[str, str],
) -> FrontDelivery:
    pareto = generation / "pareto"
    pareto.mkdir()
    hashes = {}
    if points:
        _ordinary(folder / "verified", folder=True)
    for point in points:
        index = point["eval_id"]
        name = f"pareto/point_{index}.hsc"
        source = folder / "verified" / f"{index}.hsc"
        if not _exists(source):
            raise DeliveryError(
                f"subject {index} has a successful verify row but no saved case"
            )
        hashes[name] = _copy_case(source, generation / name)
        if hashes[name] != observations.get(str(index)):
            raise DeliveryError(
                f"verified save of subject {index} changed since F1 observed its generation"
            )
        point_json = f"pareto/point_{index}.json"
        data = _json(point)
        _sync_bytes(generation / point_json, data)
        hashes[point_json] = hashlib.sha256(data).hexdigest()
    representative = selection["recommended_case_id"]
    if representative is not None:
        selected = generation / "pareto" / f"point_{representative}.hsc"
        hashes[_RECOMMENDED] = _copy_case(selected, generation / _RECOMMENDED)
    delivery = FrontDelivery(
        result.search_id,
        result.base_case_id,
        tuple(points),
        selection,
        hashes,
        _generation_digest(result),
        observations,
        result,
    )
    _sync_bytes(generation / _INDEX, _json(delivery.as_json()))
    return delivery


@contextmanager
def presentation_lock(
    search_folder: str | Path,
    *,
    expected: FrontDelivery | None = None,
    verification: VerificationResult | None = None,
    evaluator=None,
):
    """Hold the producing E1 source and presentation locks together through publication.

    A caller with an open real E1 may pass that owner to avoid reacquiring its lock.
    Every publisher acquires source protection before presentation protection.
    """
    folder = Path(search_folder).absolute()
    if folder.resolve(strict=True) != folder:
        raise DeliveryError("the search folder may not be a redirected path")
    _ordinary(folder, folder=True)
    path = folder / _OWNER_LOCK
    if _exists(path):
        _ordinary(path)
    if expected is not None:
        if not isinstance(expected, FrontDelivery):
            raise DeliveryError("the report needs its producing FrontDelivery")
        if verification is None:
            verification = expected.verification
    with ExitStack() as owner:
        try:
            owner.enter_context(
                pareto_verification.verification_source_lock(folder, evaluator)
            )
            lock = _Lock(path)
        except EvaluatorError as error:
            raise DeliveryError(
                "another publisher or evaluator owns this search"
            ) from error
        except (pareto_verification.VerificationError, SearchEvidenceError) as error:
            raise DeliveryError(
                f"cannot authenticate the source owner: {error}"
            ) from error
        owner.callback(lock.release)
        _recover(folder)
        if verification is not None:
            _current_generation(folder, verification)
        if expected is not None and (
            expected.verification_sha256 != _generation_digest(verification)
            or _owned_generation(folder, expected.search_id) != expected.files_sha256
            or not _exists(folder / _INDEX)
            or _json(_read(folder / _INDEX)) != _json(expected.as_json())
        ):
            raise DeliveryError(
                "the delivered front changed before the report could be published"
            )
        yield


def write_front(
    search_folder: str | Path,
    verification: VerificationResult,
    settings: Mapping[str, Any],
    *,
    evaluator=None,
) -> FrontDelivery:
    """Render and replace only the front previously delivered by this search.

    The verified/ cases are read only. On a weight-only invocation F1 has no
    evaluation port here. The last manifest is the commit point. A retry under
    the publication lock restores any interrupted generation first.
    """
    folder = Path(search_folder).absolute()
    if folder.resolve(strict=True) != folder:
        raise DeliveryError("the search folder may not be a redirected path")
    _ordinary(folder, folder=True)
    frozen = json.loads(_json(dict(settings)))
    with presentation_lock(folder, verification=verification, evaluator=evaluator):
        _check_sources(folder, verification, frozen)
        old = _owned_generation(folder, verification.search_id)
        observations = _case_observations(folder, verification, old)
        points, selection = _presentation(verification, frozen)
        stage = Path(tempfile.mkdtemp(dir=folder, prefix=".pareto-prepare-"))
        try:
            (stage / "old").mkdir()
            (stage / "new").mkdir()
            delivery = _stage_front(
                folder, stage / "new", points, selection, verification, observations
            )
            _install(folder, stage, lambda: _current_generation(folder, verification))
            return delivery
        finally:
            if stage.exists():
                shutil.rmtree(stage)


def _verified_record(
    point: VerifiedPoint, result: VerificationResult, settings: dict
) -> dict:
    subject, verified = point.subject, point.verify
    index = subject["eval_id"]
    after = verified["metrics"]
    for name in PROCESS_OBJECTIVES:
        metrics.finite(f"subject {index} verified {name}", after.get(name))
    gate = verified["gate"]
    slacks = gate.get("slacks")
    if not isinstance(slacks, Mapping) or not set(point.at_limit).issubset(slacks):
        raise DeliveryError(f"subject {index} has no matching signed slack evidence")
    for name, value in slacks.items():
        metrics.finite(f"subject {index} verified slack {name}", value)
    derived = _point_economics(verified, settings)
    annualization = derived.pop("annualization")
    derived.update(implied_carbon_price_USD_tCO2e=None, annualization=annualization)
    comparison, note = _discrepancy(point, result)
    return {
        "eval_id": index,
        "base_case_id": result.base_case_id,
        "x": dict(subject["x"]),
        "metrics_search": dict(subject["metrics"]),
        "metrics_verified": dict(after),
        "verified": True,
        "verification": {
            "re_solved_from": "base.hsc",
            "tolerances": "reporting",
            **comparison,
        },
        "slacks_verified": dict(slacks),
        "at_limit": list(point.at_limit),
        "scale_factor": metrics.positive(
            f"subject {index} scale_factor", verified["scale_factor"]
        ),
        "derived": derived,
        "hsc": f"pareto/point_{index}.hsc",
        "knee": False,
        "tac_minimal": False,
        "notes": note,
    }


def _knees(rows: list[list[float]], indices: list[int]) -> tuple[list[int], str]:
    """Apply the named indicator to normalized objectives only when there is a trade-off."""
    distinct = set(map(tuple, rows))
    if (
        len(distinct) < 3
        or sum(len({r[i] for r in distinct}) > 1 for i in range(3)) < 2
    ):
        return [], "Fewer than three distinct designs or two varying objectives."
    import numpy as np
    from pymoo.mcdm.high_tradeoff import HighTradeoffPoints

    with warnings.catch_warnings():
        # Pymoo processes coincident neighbors with 0/0 and omits nonfinite ratios.
        warnings.simplefilter("ignore", RuntimeWarning)
        try:
            positions = HighTradeoffPoints().do(np.asarray(rows, dtype=float))
        except ValueError as error:
            if "zero-size array to reduction operation maximum" not in str(error):
                raise
            return [], "The indicator had no finite trade-off ratios."
    picked = set() if positions is None else {tuple(rows[int(i)]) for i in positions}
    return [
        index for index, row in zip(indices, rows, strict=True) if tuple(row) in picked
    ], "pymoo.HighTradeoffPoints on the normalized verified front."


def _normalization(
    points: list[dict],
) -> tuple[dict[str, float], dict[str, float], list[list[float]]]:
    if not points:
        return {}, {}, []
    ideal = {
        k: min(p["metrics_verified"][k] for p in points) for k in PROCESS_OBJECTIVES
    }
    nadir = {
        k: max(p["metrics_verified"][k] for p in points) for k in PROCESS_OBJECTIVES
    }
    coordinates = []
    for point in points:
        row = []
        for key in PROCESS_OBJECTIVES:
            lo, hi = ideal[key], nadir[key]
            value = point["metrics_verified"][key]
            # Keep (hi-lo) finite even for opposite signs at opposite float limits.
            if not math.isfinite(hi - lo):
                value, lo, hi = value * 0.5, lo * 0.5, hi * 0.5
            row.append((value - lo) / (hi - lo) if hi > lo else 0.0)
        coordinates.append(row)
    return ideal, nadir, coordinates


def _discrepancy(point: VerifiedPoint, result: VerificationResult) -> tuple[dict, str]:
    before, after = point.subject["metrics"], point.verify["metrics"]
    missing, unknown_range, unknown_epsilon = [], [], []
    fractions, within = [], []
    for key in PRESENTATION_METRICS:
        old, new = before.get(key), after.get(key)
        if not all(type(v) in (float, int) and math.isfinite(v) for v in (old, new)):
            missing.append(key)
            continue
        if key == "purity" and not (0 <= old <= 1 and 0 <= new <= 1):
            missing.append(key)
            continue
        delta = abs(new - old)
        tol = result.epsilon.get(key)
        if tol is None:
            unknown_epsilon.append(key)
        else:
            within.append(delta <= tol)
        span = result.archive_ranges.get(key)
        if span is not None and span > 0:
            ratio = delta / span
            if math.isfinite(ratio):
                fractions.append(ratio)
            else:
                unknown_range.append(key)
        elif delta:
            unknown_range.append(key)
    messages = []
    if missing:
        messages.append(
            "Missing or invalid metric comparison for " + ", ".join(missing) + "."
        )
    if unknown_range:
        messages.append(
            "Range fraction unavailable for " + ", ".join(unknown_range) + "."
        )
    if unknown_epsilon:
        messages.append(
            "Measured epsilon unavailable for " + ", ".join(unknown_epsilon) + "."
        )
    comparison = {
        "max_diff_over_range": None
        if missing or unknown_range
        else max(fractions, default=0.0),
        "within_epsilon": False
        if False in within
        else None
        if missing or unknown_epsilon or not within
        else True,
    }
    return comparison, " ".join(messages)


def achievement_choices(
    normalized: Mapping[int, Sequence[float]], weights: Mapping[str, float]
) -> dict:
    """Minimize the largest multiplied departure, using exact comparisons for ties.

    Also retain the reciprocal scores for comparison with earlier reports.
    """
    from fractions import Fraction

    if set(weights) != set(PROCESS_OBJECTIVES):
        raise DeliveryError("weights must name each nominal objective")
    numbers = {
        key: metrics.finite("objective preference", weights[key])
        for key in PROCESS_OBJECTIVES
    }
    if min(numbers.values()) < 0 or max(numbers.values()) == 0:
        raise DeliveryError(
            "the objective weights must be nonnegative with at least one positive value"
        )
    preferences = [Fraction(numbers[name]) for name in PROCESS_OBJECTIVES]
    divisors = [value if value else Fraction(1e-10) for value in preferences]
    multiply, divide = {}, {}
    for idx, row in normalized.items():
        if type(idx) is not int or idx < 1 or len(row) != len(PROCESS_OBJECTIVES):
            raise DeliveryError(
                "a scoring row requires a positive subject ID and three normalized objectives"
            )
        deviations = [Fraction(metrics.finite("normalized objective", v)) for v in row]
        multiply[idx] = max(
            d * w for d, w in zip(deviations, preferences, strict=True) if w
        )
        divide[idx] = max(d / w for d, w in zip(deviations, divisors, strict=True))
    direct_ids, reciprocal_ids = _minima(multiply), _minima(divide)

    def displayed(scores: dict) -> dict:
        # An unrepresentable score cannot be printed as a JSON float. Its exact
        # rational stays available, with no effect on the selection comparisons.
        result = {}
        for i, score in scores.items():
            try:
                value = float(score)
            except OverflowError:
                value = None
            result[str(i)] = value if value or not score else str(score)
        return result

    direct_scores = displayed(multiply)
    return {
        "weights": numbers,
        "weight_convention": (
            "Multiply each ideal–nadir normalized departure by its workbook weight "
            "and minimize the largest weighted departure. A zero weight drops the objective."
        ),
        "asf_scores": direct_scores,
        "asf_alternatives": {
            "multiplication": {"ids": direct_ids, "scores": direct_scores},
            "division": {
                "ids": reciprocal_ids,
                "scores": displayed(divide),
                "zero_weight_divisor": 1e-10,
            },
        },
        "recommendation_status": "selected" if direct_ids else "empty",
        "recommended_ids": direct_ids,
        "recommended_case_id": min(direct_ids, default=None),
    }


def _carbon(points: list[dict], minima: list[int]) -> dict:
    by_id = {p["eval_id"]: p for p in points}
    alternatives = {}
    for p in points:
        idx = p["eval_id"]
        values = {}
        p["tac_minimal"] = idx in minima
        for baseline in minima:
            ref = by_id[baseline]
            denominator = (
                ref["metrics_verified"]["co2e_kg_t"]
                - p["metrics_verified"]["co2e_kg_t"]
            )
            value = None
            if denominator > 0:
                delta = p["derived"]["tac_USD_t"] - ref["derived"]["tac_USD_t"]
                value = metrics.finite(
                    "implied carbon price", (delta / denominator) * 1000.0
                )
            values[str(baseline)] = value
        alternatives[str(idx)] = values
        distinct = set(values.values())
        if idx not in minima and len(distinct) == 1 and None not in distinct:
            p["derived"]["implied_carbon_price_USD_tCO2e"] = next(iter(distinct))
        elif idx not in minima and values:
            why = (
                "CO2e is not lower than every TAC-minimal baseline."
                if None in distinct
                else "Tied TAC minima give different carbon prices."
            )
            p["notes"] = (p["notes"] + " " + why).strip()
    return alternatives


def _presentation(
    result: VerificationResult, settings: dict
) -> tuple[list[dict], dict]:
    points = [
        _verified_record(p, result, settings)
        for p in sorted(result.front, key=lambda p: p.subject["eval_id"])
    ]
    ids = [p["eval_id"] for p in points]
    ideal, nadir, coords = _normalization(points)
    weights = {
        name: _quantity(settings, ("run", "weights", name), "-")
        for name in PROCESS_OBJECTIVES
    }
    knees, knee_basis = _knees(coords, ids)
    for p in points:
        p["knee"] = p["eval_id"] in knees
    tac = _minima({p["eval_id"]: p["derived"]["tac_MUSD_y"] for p in points})
    extremes = {}
    for primary in PROCESS_OBJECTIVES:
        order = [primary, *(name for name in PROCESS_OBJECTIVES if name != primary)]
        keys = {
            p["eval_id"]: tuple(p["metrics_verified"][k] for k in order) for p in points
        }
        extremes[primary] = _minima(keys)
    return points, {
        "status": result.status,
        "estimator_disclosure": getattr(result, "estimator_disclosure", None) or None,
        "objective_order": list(PROCESS_OBJECTIVES),
        "ideal": ideal,
        "nadir": nadir,
        **achievement_choices(dict(zip(ids, coords, strict=True)), weights),
        "knee_ids": knees,
        "knee_basis": knee_basis,
        "extreme_ids": extremes,
        "tac_minimal_ids": tac,
        "settings_identity_sha256": settings_identity_sha256(settings),
        "carbon_by_baseline": _carbon(points, tac),
    }


def plausibility_findings(
    verification: VerificationResult, variables, screening: Mapping | None
) -> tuple[dict, ...]:
    """Build F2's A4/W8 evidence table. These checks cannot remove a point or cause a solve."""
    from sketch2sim.optim.variables import VariablesFile, parse_variables

    if not isinstance(variables, VariablesFile):
        variables = parse_variables(variables)
    effects = screening.get("variables", {}) if screening else {}
    findings = []
    for point in verification.front:
        subject = point.subject["eval_id"]
        raw = point.verify.get("raw") or {}
        hidden = point.verify["gate"].get("hidden") or {}

        def add(criterion, inputs, evidence, source, disposition):
            findings.append(
                {
                    "subject_eval_id": subject,
                    "criterion": criterion,
                    "input": inputs,
                    "evidence": evidence,
                    "source": source,
                    "disposition": disposition,
                }
            )

        for variable in variables.variables:
            name = variable.id
            value = point.subject["x"].get(name)
            bounds = variable.numeric_bounds()
            proof = {
                "variable": name,
                "value": value,
                "unit": variable.unit,
                "bounds": list(bounds) if bounds else None,
            }
            known = value is not None and bounds is not None
            add(
                "variable at bound",
                proof,
                variable.justification,
                variable.provenance,
                "at bound"
                if known and value in bounds
                else "inside bounds"
                if known and bounds[0] < value < bounds[1]
                else "outside bounds"
                if known
                else "input unavailable",
            )
            e = effects.get(name, {})
            if e.get("kept") and type(e.get("one_signed")) is bool:
                add(
                    "one_signed",
                    name,
                    e.get("reason"),
                    "screening.json",
                    "no modelled penalty opposes it"
                    if e["one_signed"]
                    else "checked, flag clear",
                )
        checked_approaches = False
        for constraint in variables.outcome_entries():
            if constraint.constraint.type != "temperature_approach":
                continue
            checked_approaches = True
            value = point.verify["gate"]["slacks"].get(constraint.id)
            add(
                "temperature approach",
                constraint.id,
                value,
                constraint.as_entry(),
                "input unavailable"
                if value is None
                else "at limit"
                if constraint.id in point.at_limit
                else "below required approach"
                if value < 0
                else "above required approach",
            )
        if not checked_approaches:
            add(
                "temperature approach",
                "verified terminal temperatures",
                None,
                "AGENT_STRUCTURE_PLAN §7.2",
                "mapped threshold unavailable",
            )
        for label, evidence, requirement in (
            (
                "energy-balance closure",
                None,
                "Total inlet/outlet enthalpy and an approved closure tolerance.",
            ),
            (
                "compressor discharge temperature",
                raw.get("stream_T_C"),
                "Mapped compressor outlet and its approved temperature limit.",
            ),
            (
                "reflux ratio versus stage count",
                raw.get("reflux_ratio"),
                "Verified reflux ratio, stage count and approved paired criterion.",
            ),
            (
                "iteration count",
                hidden.get("columns"),
                "Measured iteration count and a sourced reporting threshold.",
            ),
        ):
            add(
                label,
                requirement,
                evidence,
                "AGENT_STRUCTURE_PLAN §7.2",
                "criterion or required reading unavailable",
            )
    return tuple(findings)
