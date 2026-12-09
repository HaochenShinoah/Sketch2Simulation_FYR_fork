"""Read-only proof of the C0 settings that produced a search ledger's invocations."""

from __future__ import annotations

import re
import stat
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import TYPE_CHECKING

from .engine.config import optimizer_settings
from .run_folder import RunFolder, sha256_bytes
from .settings import settings_identity_sha256, settings_sha256
from .spec_manifest import canonical_json

if TYPE_CHECKING:
    from .evaluator import SearchIdentity


class SearchEvidenceError(ValueError):
    """The durable evidence cannot identify the physical settings of this search."""


def ordinary_path(
    path: Path, *, directory: bool = False, allow_missing: bool = False
) -> Path:
    """Reject directory redirects and aliased files before any read, lock or publication."""
    path = Path(path).absolute()
    if ".." in path.parts:
        raise SearchEvidenceError(f"parent traversal in evidence path {path}")
    for item in (*reversed(path.parents), path):
        try:
            observed = item.lstat()
        except FileNotFoundError:
            if allow_missing:
                continue
            raise SearchEvidenceError(f"missing evidence path {item}") from None
        folder = item != path or directory
        redirect = getattr(observed, "st_file_attributes", 0) & getattr(
            stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0
        )
        kind = (
            stat.S_ISDIR(observed.st_mode) if folder else stat.S_ISREG(observed.st_mode)
        )
        if redirect or not kind or (not folder and observed.st_nlink != 1):
            raise SearchEvidenceError(f"aliased or nonregular evidence path {item}")
    return path


def _invocations(folder: RunFolder) -> dict[str, dict]:
    ordinary_path(folder.manifest_path)
    manifest = folder.read_manifest()
    if not isinstance(manifest, dict) or not isinstance(
        manifest.get("invocations"), list
    ):
        raise SearchEvidenceError("the run has no C0 invocation manifest")
    entries = {}
    for entry in manifest["invocations"]:
        if (
            not isinstance(entry, dict)
            or not isinstance(entry.get("run_id"), str)
            or not entry["run_id"].strip()
        ):
            raise SearchEvidenceError("invalid C0 invocation record")
        run_id = entry["run_id"]
        if run_id in entries:
            raise SearchEvidenceError(f"duplicate C0 invocation {run_id}")
        entries[run_id] = entry
    return entries


def _matches_claims(entry, identity, base):
    claims = {
        "search_id": identity.search_id,
        "manifest_sha256": identity.manifest_sha256,
    }
    if base is not None:
        claims["base_case_id"] = base
    m2 = entry.get("m2", {})
    return (
        isinstance(m2, Mapping)
        and all(
            source[key] == value
            for source in (entry, m2)
            for key, value in claims.items()
            if key in source
        )
        and m2.get("settings_sha256", entry.get("settings_sha256"))
        == entry.get("settings_sha256")
    )


def _snapshot(folder, entry, identity, cache):
    run_id, digest = entry["run_id"], entry.get("settings_sha256")
    if not _valid_digest(digest):
        raise SearchEvidenceError(
            f"the producing C0 invocation {run_id} has no frozen settings"
        )
    if (
        entry.get("settings_identity_sha256", identity.settings_identity_sha256)
        != identity.settings_identity_sha256
    ):
        raise SearchEvidenceError(
            f"C0 invocation {run_id} records a different settings identity"
        )
    if digest not in cache:
        ordinary_path(folder.state_path(digest))
        data = folder.read_state(digest)
        if (
            not isinstance(data, dict)
            or data.get("sha256") != digest
            or settings_sha256(data) != digest
        ):
            raise SearchEvidenceError(
                f"damaged frozen settings of C0 invocation {run_id}"
            )
        run_name = data.get("run", {}).get("run_name")
        if run_name is not None and (
            not isinstance(run_name, Mapping)
            or run_name.get("value") != folder.run_name
        ):
            raise SearchEvidenceError(
                f"frozen settings of {run_id} name a different C0 run folder"
            )
        if settings_identity_sha256(data) != identity.settings_identity_sha256:
            raise SearchEvidenceError(
                f"C0 invocation {run_id} has a different physical settings projection"
            )
        cache[digest] = data
    return cache[digest]


def verified_presentation_settings(
    folder: RunFolder, digest: str, identity: SearchIdentity
) -> dict:
    """Authenticate the requested settings contents. Presentation establishes no search participation."""
    if not _valid_digest(digest):
        raise SearchEvidenceError("invalid presentation settings digest")
    for entry in _invocations(folder).values():
        if entry.get("settings_sha256") == digest:
            return _snapshot(folder, entry, identity, {})
    raise SearchEvidenceError(
        "no C0 invocation published the requested presentation settings"
    )


def verified_invocation_settings(
    folder: RunFolder,
    rows: Sequence[Mapping],
    identity: SearchIdentity,
    *,
    current_run_id: str | None = None,
    settings_digests: Sequence[str] = (),
    base_case_id: str | None = None,
) -> dict[str, dict]:
    """Authenticate ledger producers, the bound E1 and any full digest from this search's optimizer config.

    The E1 row links an older invocation that lacks explicit search attribution. A durable
    optimizer config links its recorded full digest for a zero-paid invocation. Both reject
    contradictory explicit search, gated-manifest or base-case attribution. Presentation
    settings are authenticated separately and do not become search stops.
    """
    entries = _invocations(folder)
    requested = {}
    base = base_case_id
    for row in rows:
        run_id, digest = row.get("run_id"), row.get("settings_sha256")
        if (
            not isinstance(run_id, str)
            or not run_id.strip()
            or not _valid_digest(digest)
        ):
            raise SearchEvidenceError(
                "a ledger row lacks its C0 invocation or frozen settings digest"
            )
        if requested.setdefault(run_id, digest) != digest:
            raise SearchEvidenceError(
                "one invocation claims different frozen settings in the ledger"
            )
        row_base = row.get("base_case_id")
        if (
            not isinstance(row_base, str)
            or not row_base.strip()
            or (base is not None and row_base != base)
        ):
            raise SearchEvidenceError(
                "the C0 evidence refers to inconsistent ledger base cases"
            )
        base = row_base
    if current_run_id is not None:
        if not isinstance(current_run_id, str) or not current_run_id.strip():
            raise SearchEvidenceError("the requested C0 invocation is unnamed")
        requested.setdefault(current_run_id, None)

    cache = {}
    by_run = {}
    for run_id, expected in requested.items():
        entry = entries.get(run_id)
        if entry is None:
            raise SearchEvidenceError(f"missing producing C0 invocation {run_id}")
        if not _matches_claims(entry, identity, base):
            raise SearchEvidenceError(
                f"C0 invocation {run_id} claims a different search, base or source"
            )
        if expected is not None and entry.get("settings_sha256") != expected:
            raise SearchEvidenceError(
                f"the producing C0 invocation {run_id} names different settings"
            )
        by_run[run_id] = _snapshot(folder, entry, identity, cache)

    for digest in settings_digests:
        if not _valid_digest(digest):
            raise SearchEvidenceError("invalid requested historical C0 digest")
        if digest in cache:
            continue
        # The config from this actual search identifies the full snapshot. Keep one
        # attributable source even if other invocations froze identical contents.
        for run_id, entry in entries.items():
            if entry.get("settings_sha256") != digest or not _matches_claims(
                entry, identity, base
            ):
                continue
            if entry.get("m2", {}).get("purpose", "search") != "search":
                continue
            by_run[run_id] = _snapshot(folder, entry, identity, cache)
            break
        else:
            raise SearchEvidenceError(
                "no compatible C0 invocation published the optimizer configuration's settings"
            )
    return by_run


_TERMINAL_FIELDS = (
    "search_id",
    "manifest_sha256",
    "variables_sha256",
    "settings_identity_sha256",
    "evaluation_code_version",
    "seed",
    "e4",
    "frame",
    "reference_point",
    "stop_limits",
    "stop_rule",
)


def terminal_generation_sha256(
    folder: RunFolder,
    identity: SearchIdentity,
    base_case_id: str,
    rows: Sequence[Mapping],
) -> str:
    """Hash E3's retained search state and ordered paid E1 rows under the caller's E1 lease."""
    from .engine.record import CONFIG_JSON, SCREENING_JSON, SEARCH_JSON, read_json
    from .evaluator import SEARCH_ORIGINS

    root = ordinary_path(folder.path / "search" / identity.search_id, directory=True)
    record = read_json(ordinary_path(root / SEARCH_JSON))
    if not isinstance(record, Mapping) or record.get("search_id") != identity.search_id:
        raise SearchEvidenceError(
            "the terminal generation belongs to a different search"
        )
    paid = []
    for row in rows:
        if row.get("origin") not in SEARCH_ORIGINS:
            continue
        if (
            row.get("manifest_sha256") != identity.manifest_sha256
            or row.get("base_case_id") != base_case_id
        ):
            raise SearchEvidenceError(
                "the paid generation belongs to a different search base"
            )
        paid.append(sha256_bytes(canonical_json(dict(row))))
    return sha256_bytes(
        canonical_json(
            {
                "search_id": identity.search_id,
                "base_case_id": base_case_id,
                "search": {
                    key: record[key] for key in _TERMINAL_FIELDS if key in record
                },
                "optimizer_config": read_json(
                    ordinary_path(root / CONFIG_JSON, allow_missing=True)
                ),
                "screening": read_json(
                    ordinary_path(root / SCREENING_JSON, allow_missing=True)
                ),
                "paid_row_sha256": paid,
            }
        )
    )


def _paid_ledger_rows(folder, identity, base):
    from .evaluator import LEDGER_NAME, SEARCH_ORIGINS, Ledger

    root = ordinary_path(folder.path / "search" / identity.search_id, directory=True)
    ordinary_path(root / LEDGER_NAME, allow_missing=True)
    rows = Ledger(root).rows
    if any(
        row.get("base_case_id") != base
        or row.get("manifest_sha256") != identity.manifest_sha256
        for row in rows
    ):
        raise SearchEvidenceError("the terminal ledger belongs to another search base")
    return tuple(row for row in rows if row.get("origin") in SEARCH_ORIGINS)


def _ordered_paid_invocations(folder, identity, base, supplied):
    """An old caller may have only the distinct IDs; recover their extent from E1 itself."""
    if supplied is not None and not isinstance(supplied, (set, frozenset)):
        return tuple(supplied)
    ordered = tuple(row["run_id"] for row in _paid_ledger_rows(folder, identity, base))
    if supplied is not None and set(ordered) != supplied:
        raise SearchEvidenceError(
            "the terminal owners differ from the durable paid ledger"
        )
    return ordered


def _at_paid_extent(receipt, run_id, ordered):
    """Check the closing writer's own native accounting against the complete paid ledger."""
    extent = len(ordered)
    if "paid_after" in receipt and (
        type(receipt["paid_after"]) is not int or receipt["paid_after"] != extent
    ):
        return False
    if "paid_this_invocation" in receipt and (
        type(receipt["paid_this_invocation"]) is not int
        or receipt["paid_this_invocation"] != ordered.count(run_id)
    ):
        return False
    if "paid_before" in receipt:
        before = receipt["paid_before"]
        if (
            type(before) is not int
            or not 0 <= before <= extent
            or any(owner != run_id for owner in ordered[before:])
        ):
            return False
    # A paid tail supplies its own independent link for older accounts without counts.
    # Any other closing invocation must attest that it opened and closed at this extent.
    return run_id == ordered[-1] or (
        receipt.get("paid_before") == extent == receipt.get("paid_after")
    )


def _blocking_subproblems(receipt, stop):
    partial = receipt.get("incomplete_subproblems", [])
    if not isinstance(partial, list):
        return True
    if not partial:
        return False
    # E3 ends immediately on E1's global budget control, before COBYQA returns
    # a native status. An ambiguous/failed native result is a different outcome.
    return not (
        stop == "solve_budget"
        and len(partial) == 1
        and isinstance(partial[0], Mapping)
        and partial[0].get("reason") == "solve_budget"
        and "solver_status" in partial[0]
        and partial[0]["solver_status"] is None
    )


def _native_termination_agrees(event):
    """Check BackboneRun.report against the precedence of backbone._solve's native return."""
    reason = event.get("reason")
    if not isinstance(reason, str):
        return False
    if reason not in {
        "call_limit",
        "allowance_spent",
        "native_radius_exit_without_feasible_point",
        "solver_finished",
    }:
        # An evaluator budget refusal can escape the objective before SciPy returns.
        # Its null solver fields are checked against the incomplete-run summary.
        return True

    status, success = event.get("solver_status"), event.get("solver_success")
    if ("solver_status" in event and type(status) is not int) or (
        "solver_success" in event and type(success) is not bool
    ):
        return False
    for key in (
        "allowance",
        "objective_calls",
        "remaining_calls",
        "new_rows",
        "served_calls",
    ):
        if key in event and (type(event[key]) is not int or event[key] < 0):
            return False
    remaining = event.get("remaining_calls")
    if "allowance" in event and "objective_calls" in event:
        computed = event["allowance"] - event["objective_calls"]
        if computed < 0 or remaining is not None and remaining != computed:
            return False
        remaining = computed

    caps = event.get("caps")
    if "caps" in event and (
        not isinstance(caps, Mapping)
        or any(
            type(value) not in (int, float) or not 0 < value < float("inf")
            for value in caps.values()
        )
    ):
        return False
    notice = "no cap-feasible point found, not proof that the caps cannot be met"
    no_cap_feasible = None
    if "cap_outcome" in event:
        if event["cap_outcome"] != notice or caps == {}:
            return False
        no_cap_feasible = True
    elif caps and {"remaining_calls", "new_rows", "served_calls"} <= event.keys():
        if event["new_rows"] + event["served_calls"] > 0:
            # Current native reports name the cap outcome whenever no point met it.
            if "best_eval_id" in event and event["best_eval_id"] is None:
                return False
            no_cap_feasible = False
    if reason == "call_limit":
        return status is None or status == 5
    if reason == "allowance_spent":
        return (status is None or status == 6) and (remaining is None or remaining == 0)
    if status == 5 or status == 6 and remaining == 0:
        return False
    if reason == "native_radius_exit_without_feasible_point":
        return (
            (status is None or status == 0)
            and caps != {}
            and no_cap_feasible is not False
        )
    if status == 0 and caps and no_cap_feasible:
        return False
    # A nonzero status other than a call/iteration limit can finish successfully.
    # An old event may omit either native field entirely.
    return status is None or status == 0 or success is not False


def _events_agree(receipt):
    """Cross-check a present E3 event journal with its M2 incomplete-run summary."""
    # Older C0 records may contain only the independently checked summary.
    if "events" not in receipt:
        return True
    events = receipt["events"]
    if not isinstance(events, list) or not all(isinstance(e, Mapping) for e in events):
        return False
    if any(e.get("backbone") == "incomplete" for e in events):
        return False
    runs = [e for e in events if "backbone_run" in e]
    partial = receipt.get("incomplete_subproblems", [])
    completed = {
        "call_limit",
        "allowance_spent",
        "solver_finished",
        "native_radius_exit_without_feasible_point",
        "hidden_failure",
    }
    if not all(_native_termination_agrees(event) for event in runs):
        return False
    incomplete = [e for e in runs if e.get("reason") not in completed]
    if len(incomplete) != len(partial):
        return False
    for event, summary in zip(incomplete, partial, strict=True):
        for key, summary_key in (
            ("reason", "reason"),
            ("name", "name"),
            ("new_rows", "new_rows"),
            ("served_calls", "served"),
            ("solver_status", "solver_status"),
        ):
            if key in event and summary_key in summary:
                observed, claimed = event[key], summary[summary_key]
                if type(observed) is not type(claimed) or observed != claimed:
                    return False
    return True


def _finished_search(receipt, run_id, ordered, stop):
    return (
        receipt.get("purpose") == "search"
        and receipt.get("stop_rule") == stop
        and receipt.get("disposition") == "complete"
        and receipt.get("entered", True) is True
        and "observed_terminal" not in receipt
        and not _blocking_subproblems(receipt, stop)
        and _events_agree(receipt)
        and _at_paid_extent(receipt, run_id, ordered)
    )


def _names_search(entry, identity, base):
    receipt = entry["m2"]
    return (
        receipt.get("search_id", entry.get("search_id")) == identity.search_id
        and receipt.get("base_case_id", entry.get("base_case_id")) == base
    )


def _terminal_reference(owner, proof):
    if not isinstance(proof, Mapping):
        raise SearchEvidenceError("a terminal link is missing its producer proof")
    source_ids = proof.get("source_run_ids")
    digest = proof.get("generation_sha256")
    stop = proof.get("stop_rule")
    if (
        not isinstance(source_ids, list)
        or not source_ids
        or not all(isinstance(source_id, str) and source_id for source_id in source_ids)
        or len(set(source_ids)) != len(source_ids)
        or owner in source_ids
        or not _valid_digest(digest)
        or not isinstance(stop, str)
        or not stop
    ):
        raise SearchEvidenceError(
            "invalid source IDs, stop or digest in a terminal link"
        )
    return source_ids, stop, digest


def _observation_proof(observer_id, receipt, ordered):
    """Validate the record of an untouched read, including a failure before E3 returned."""
    proof = receipt.get("observed_terminal")
    if not isinstance(proof, Mapping):
        raise SearchEvidenceError(
            "a zero-row observer lacks its independent terminal proof"
        )
    source_ids, stop, digest = _terminal_reference(observer_id, proof)
    disposition = receipt.get("disposition")
    # A completed reader has E3's returned entered/stop. A failed or in-flight
    # attempt has only its authenticated pre-entry target until E3 returns.
    waiting = disposition in ("measuring", "failed")
    if (
        disposition != "complete"
        and not waiting
        or receipt.get("entered", False if waiting else None) is not False
        or receipt.get("stop_rule", stop if waiting else None) != stop
        or "terminal_generation_sha256" in receipt
        or "predecessor_terminal" in receipt
        or receipt.get("events", []) != []
        or receipt.get("incomplete_subproblems", []) != []
        or type(receipt.get("paid_this_invocation")) is not int
        or receipt["paid_this_invocation"] != 0
        or observer_id in ordered
        or type(receipt.get("paid_after")) is not int
        or receipt["paid_after"] != len(ordered)
    ):
        raise SearchEvidenceError(
            "the proposed zero-row observer has a contradictory search account"
        )
    return source_ids, stop, digest


def _observer_generation(
    folder, entry, entries, identity, base, ordered, generation, cache
):
    """Require a genuine other producer and its complete original search funding."""
    source_ids, stop, digest = _observation_proof(entry["run_id"], entry["m2"], ordered)
    limits = optimizer_settings(_snapshot(folder, entry, identity, cache)).stop_limits()
    if digest == generation:
        from .engine.record import CONFIG_JSON, SEARCH_JSON, read_json

        root = ordinary_path(
            folder.path / "search" / identity.search_id, directory=True
        )
        record = read_json(ordinary_path(root / SEARCH_JSON))
        # The initial pre-E4 design re-enters even at the same limits. Only a
        # stopped configured search takes E3's unchanged-generation read path.
        if (
            not isinstance(
                read_json(ordinary_path(root / CONFIG_JSON, allow_missing=True)),
                Mapping,
            )
            or record.get("stop_rule") != stop
            or record.get("stop_limits") != limits
        ):
            raise SearchEvidenceError(
                "the observed stop or limits do not match E3's unchanged generation"
            )
    for source_id in source_ids:
        source = entries.get(source_id)
        account = source.get("m2", {}) if source is not None else {}
        if (
            source is None
            or not _matches_claims(source, identity, base)
            or not _finished_search(account, source_id, ordered, stop)
            or (source_id != ordered[-1] and not _names_search(source, identity, base))
            or account.get("terminal_generation_sha256", generation) != digest
            or optimizer_settings(
                _snapshot(folder, source, identity, cache)
            ).stop_limits()
            != limits
        ):
            raise SearchEvidenceError(
                "a terminal observation lacks an independent closing source at its generation and funding limits"
            )
    return source_ids, digest


def _predecessors(folder, entries, roots, identity, base, ordered, cache):
    """Follow actual pre-entry source IDs. A registration's position is no finish order."""
    superseded = set()
    active = set()

    def visit(run_id):
        receipt = entries[run_id]["m2"]
        if "predecessor_terminal" not in receipt:
            return
        if run_id in active:
            raise SearchEvidenceError("cyclic terminal predecessor evidence")
        if run_id in superseded:
            return
        active.add(run_id)
        source_ids, prior_stop, prior_digest = _terminal_reference(
            run_id, receipt["predecessor_terminal"]
        )
        settings = []
        for source_id in source_ids:
            source = entries.get(source_id)
            account = source.get("m2") if source is not None else None
            if (
                not isinstance(account, Mapping)
                or not _matches_claims(source, identity, base)
                or not _names_search(source, identity, base)
                or not _finished_search(account, source_id, ordered, prior_stop)
                or account.get("terminal_generation_sha256") != prior_digest
            ):
                raise SearchEvidenceError(
                    "a terminal predecessor has no authenticated closing source"
                )
            settings.append(
                optimizer_settings(
                    _snapshot(folder, source, identity, cache)
                ).stop_limits()
            )
            visit(source_id)
            superseded.add(source_id)
        if any(limits != settings[0] for limits in settings[1:]):
            raise SearchEvidenceError(
                "a terminal predecessor has conflicting funding limits"
            )
        active.remove(run_id)

    for run_id in roots:
        visit(run_id)
    return superseded


def terminal_invocation_settings(
    folder, identity, base, stop, *, paid_run_ids=None, publishing_run_id=None
):
    """Yield every corroborating possible closer of this terminal at its paid extent.

    The last paid row identifies its writer. Later zero-row searches can supersede
    it. C0 retains registration order, so if several open at the final extent, each
    must support the same stop and limits before any candidate can be used.
    """
    ordered = _ordered_paid_invocations(folder, identity, base, paid_run_ids)
    if not ordered:
        return
    entries = _invocations(folder)
    paid_tail = ordered[-1]
    if paid_tail not in entries or not _matches_claims(
        entries[paid_tail], identity, base
    ):
        raise SearchEvidenceError(
            "no matching producing C0 invocation owns the final paid row"
        )
    zero_closers = []
    observers = set()
    for run_id, entry in entries.items():
        receipt = entry.get("m2", {})
        if (
            not isinstance(receipt, Mapping)
            or receipt.get("purpose") != "search"
            or not _names_search(entry, identity, base)
        ):
            continue
        reading = "observed_terminal" in receipt or receipt.get("entered") is False
        before = receipt.get("paid_before")
        if reading and (
            type(before) is not int
            or not 0 <= before <= len(ordered)
            or receipt.get("paid_after") == len(ordered)
            and before != len(ordered)
        ):
            raise SearchEvidenceError(
                "the proposed observer has an unsupported paid extent"
            )
        if type(before) is not int or before != len(ordered):
            continue
        if not _matches_claims(entry, identity, base):
            if reading:
                raise SearchEvidenceError(
                    "the proposed observer has conflicting C0 search or funding claims"
                )
            continue
        if reading:
            observers.add(run_id)
        else:
            zero_closers.append(run_id)

    cache = {}
    closers = sorted(zero_closers) or [paid_tail]
    generation = None
    if observers or any(
        {"predecessor_terminal", "terminal_generation_sha256"}.intersection(
            entries[k].get("m2", {})
        )
        for k in closers
    ):
        paid = _paid_ledger_rows(folder, identity, base)
        if tuple(row["run_id"] for row in paid) != ordered:
            raise SearchEvidenceError(
                "the protected paid generation differs from the supplied ledger"
            )
        generation = terminal_generation_sha256(folder, identity, base, paid)
    prior_sources = set()
    for run_id in observers:
        source_ids, observed = _observer_generation(
            folder, entries[run_id], entries, identity, base, ordered, generation, cache
        )
        if observed != generation:
            prior_sources.update(source_ids)

    # Only checked, genuinely entered results may supersede a prior zero-paid close.
    # At publication M2 has E3's returned result under the E1 lease. Its own final
    # SHA cannot already be in C0. The ordinary F1 reader never supplies this argument.
    roots = [
        k
        for k in closers
        if generation is not None
        and entries[k].get("m2", {}).get("terminal_generation_sha256") == generation
        and _finished_search(entries[k]["m2"], k, ordered, stop)
    ]
    publishing = publishing_run_id is not None
    if publishing:
        entry = entries.get(publishing_run_id, {})
        receipt = entry.get("m2", {})
        if (
            publishing_run_id != folder.run_id
            or receipt.get("purpose") != "search"
            or receipt.get("disposition") != "measuring"
            or not _matches_claims(entry, identity, base)
            or not _names_search(entry, identity, base)
        ):
            raise SearchEvidenceError(
                "terminal publication needs the current measuring C0 invocation"
            )
        if receipt.get("paid_before") == len(ordered):
            roots.append(publishing_run_id)

    # A historical observer can also attest the predecessor of its own source.
    roots.extend(prior_sources)
    prior_sources.update(
        _predecessors(folder, entries, roots, identity, base, ordered, cache)
    )
    current = [k for k in closers if k not in prior_sources and k != publishing_run_id]
    snapshots = {}
    for run_id in current:
        entry = entries[run_id]
        receipt = entry.get("m2", {})
        if receipt and not _finished_search(receipt, run_id, ordered, stop):
            continue
        if (prior_sources or "terminal_generation_sha256" in receipt) and (
            receipt.get("terminal_generation_sha256") != generation
        ):
            raise SearchEvidenceError(
                "the closing source disagrees with the protected terminal generation"
            )
        snapshots[run_id] = _snapshot(folder, entry, identity, cache)

    if not snapshots and not publishing:
        return
    if len(snapshots) != len(current):
        raise SearchEvidenceError(
            "conflicting zero-row C0 closes at the same paid extent do not establish a terminal"
        )
    if len(snapshots) > 1:
        limits = [optimizer_settings(data).stop_limits() for data in snapshots.values()]
        if any(other != limits[0] for other in limits[1:]):
            raise SearchEvidenceError(
                "conflicting zero-row C0 stop limits at the same paid extent"
            )
    yield from snapshots.items()


def _valid_digest(value) -> bool:
    return isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value) is not None
