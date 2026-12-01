"""Read the first cs4 search's stored evidence for the two diagnostics in plan §7.1.

Run with `python -B -m tools.optim.cs4_morris_diagnostic SEARCH_FOLDER
--run-id C0_ID --proposal-index N`. The index is zero-based within that invocation.
The report goes to stdout. Neither diagnostic receives an evaluation or acquisition port.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

from sketch2sim.optim.engine import backbone
from sketch2sim.optim.engine.config import (
    E4Fields,
    default_e4,
    optimizer_settings,
    require_settings_sha256,
)
from sketch2sim.optim.engine.designs import morris_trajectories
from sketch2sim.optim.engine.feasibility import measured_scaled_slack
from sketch2sim.optim.engine.loop import inspect_search_history
from sketch2sim.optim.engine.record import (
    CONFIG_JSON,
    SCREENING_JSON,
    SEARCH_JSON,
    SearchRecord,
    read_json,
)
from sketch2sim.optim.engine.reference import ReferencePoint, objective_value
from sketch2sim.optim.engine.rows import converged, search_rows
from sketch2sim.optim.engine.screening import screen, screening_metrics
from sketch2sim.optim.engine.space import SearchSpec, Space, stream_seed
from sketch2sim.optim.evaluator import (
    LEDGER_NAME,
    Ledger,
    Request,
    _same_x,
    search_identity,
)
from sketch2sim.optim.pareto_verification import _checked_links
from sketch2sim.optim.run_folder import RunFolder, sha256_bytes
from sketch2sim.optim.search_evidence import (
    _TERMINAL_FIELDS,
    _at_paid_extent,
    _finished_search,
    _names_search,
    _observation_proof,
    _predecessors,
    ordinary_path,
    terminal_generation_sha256,
    terminal_invocation_settings,
    verified_invocation_settings,
)
from sketch2sim.optim.spec_manifest import canonical_json
from sketch2sim.optim.variables import load_variables


class EvidenceError(ValueError):
    """The archive cannot support this comparison."""


def require(condition, reason):
    if not condition:
        raise EvidenceError(reason)


def ids(rows):
    return [row["eval_id"] for row in rows]


def missing(reason):
    return {"status": "unavailable", "reason": str(reason)}


def file_digest(path):
    with ordinary_path(path).open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def morris_comparison(
    spec, settings, rows, *, phase_complete=False, validate_prefix=None
):
    """Recreate the original ordered design once, including repeated E1 returns."""
    linear = Space(spec)
    design = morris_trajectories(
        len(spec.searched), settings.morris_r, stream_seed(settings.seed, "morris")
    )
    # E1 serves the earliest search-family match and preserves its original origin.
    lookup = {}
    for row in rows:
        lookup.setdefault(tuple(sorted(row["x"].items())), row)
    paths = []
    for path in design:
        matched = []
        for point in path.points:
            x = linear.x_from_unit(point, ids=spec.searched)
            row = lookup.get(tuple(sorted(x.items())))
            if row is None:
                break
            matched.append(row)
        if len(matched) != len(path.points):
            break
        paths.append(matched)
    comparisons = {}
    metrics = screening_metrics(spec.purity_min)
    for count in (4, 6, 10):
        if count > len(paths):
            comparisons[str(count)] = missing(
                f"{len(paths)} complete ordered trajectories supported out of {len(design)} configured"
            )
            continue
        looked_up = paths[:count]
        if validate_prefix is not None:
            try:
                validate_prefix(max(r["eval_id"] for path in looked_up for r in path))
            except ValueError as error:
                comparisons[str(count)] = missing(error)
                continue
        result = screen(design[:count], looked_up, spec.searched, metrics)
        default = default_e4(result, spec)
        comparisons[str(count)] = {
            "status": "available" if phase_complete else "coordinates_only",
            "basis": "E3 corroborates the phase-0 design"
            if phase_complete
            else "All coordinates in this prefix have observations, but E3 did not record completion of the design",
            "kept_by_default_e4": list(default.active_variables),
            "rules": default.rules,
            "trajectory_eval_ids": [ids(path) for path in looked_up],
            "survived": result.survived,
            "survived_by_metric": {
                v: {
                    m: sum(value is not None for value in effects)
                    for m, effects in metrics_by_name.items()
                }
                for v, metrics_by_name in result.effects.items()
            },
            "usable_metrics": result.usable,
            "skipped_metrics": result.skipped,
            "normalized_mu_star": result.normalized,
        }
    return comparisons


def historical_generation(record, paid, identity, base, stop, settings, expected):
    """Verify an earlier seal across the mutable E3 replay fields and stage boundaries."""
    limits = optimizer_settings(settings).stop_limits()
    state = {k: record.data[k] for k in _TERMINAL_FIELDS if k in record.data}
    state.update(stop_rule=stop, stop_limits=limits)
    config = read_json(ordinary_path(record.folder / CONFIG_JSON, allow_missing=True))
    screening = read_json(
        ordinary_path(record.folder / SCREENING_JSON, allow_missing=True)
    )
    if config is not None:
        # E3._check_replay fixes all other archived configuration fields.
        config = {
            **config,
            "settings_sha256": settings["sha256"],
            "solve_budget": limits["solve_budget"],
            "stopping": {k: v for k, v in limits.items() if k != "solve_budget"},
        }
    payload = {
        "search_id": identity.search_id,
        "base_case_id": base,
        "paid_row_sha256": [sha256_bytes(canonical_json(row)) for row in paid],
    }
    # E3 can close before E4, after E4, or after freezing the phase-1 boundary.
    # Only equality to the original C0 digest establishes a historical snapshot.
    pre_boundary = {
        k: v for k, v in state.items() if k not in ("frame", "reference_point")
    }
    early = {k: v for k, v in pre_boundary.items() if k != "e4"}
    for fields, cfg, screen_data in (
        (state, config, screening),
        (pre_boundary, config, screening),
        (early, None, None),
    ):
        digest = sha256_bytes(
            canonical_json(
                {
                    **payload,
                    "search": fields,
                    "optimizer_config": cfg,
                    "screening": screen_data,
                }
            )
        )
        if digest == expected:
            return cfg is None
    raise EvidenceError(
        "the historical paid prefix or E3 evidence differs from the protected terminal generation"
    )


def check_protected_history(
    run, record, entries, identity, base, current, closers, generation
):
    """Authenticate each protected paid prefix and any intervening E1 or M2 re-entry."""
    owners = [row["run_id"] for row in current]
    by_id = {e["run_id"]: e for e in entries}
    accounts = {
        k: e["m2"]
        for k, e in by_id.items()
        if isinstance(e.get("m2"), dict)
        and e["m2"].get("purpose") == "search"
        and (_names_search(e, identity, base) or k in owners)
    }
    states = {}

    def state(k):
        if k not in states:
            states[k] = verified_invocation_settings(
                run, (), identity, base_case_id=base, current_run_id=k
            )[k]
        return states[k]

    # A verified reader of a legacy producer can be its only surviving generation digest.
    protected = {}
    observed = {}
    checked_pending = set()
    for k, account in accounts.items():
        if (
            "terminal_generation_sha256" not in account
            and "observed_terminal" not in account
        ):
            continue
        size = account.get("paid_after")
        require(
            type(size) is int and 0 < size <= len(owners),
            "the protected C0 paid extent disagrees with the current ledger",
        )
        prefix = owners[:size]
        if "observed_terminal" in account:
            sources, stop, digest = _observation_proof(k, account, prefix)
            require(
                account.get("paid_before") == size,
                "the protected terminal observer has a different starting extent",
            )
        else:
            sources, stop, digest = (
                [k],
                account.get("stop_rule"),
                account["terminal_generation_sha256"],
            )
        for source in sources:
            receipt = accounts.get(source, {})
            checked_receipt = receipt
            if (
                source == k
                and receipt.get("disposition") == "measuring"
                and receipt.get("entered") is True
            ):
                # M2 persists the checked digest under the lease before publishing its final
                # disposition. Validate the other closure fields and retain its partial status.
                checked_receipt = {**receipt, "disposition": "complete"}
                checked_pending.add(source)
            require(
                _finished_search(checked_receipt, source, prefix, stop)
                and receipt.get("terminal_generation_sha256", digest) == digest
                and optimizer_settings(state(source)).stop_limits()
                == optimizer_settings(state(k)).stop_limits(),
                "the protected terminal generation lacks its independent original C0 search and funding",
            )
            key = source, size
            if source != k:
                observed.setdefault(key, []).append(k)
            require(
                protected.setdefault(key, (stop, digest)) == (stop, digest),
                "C0 contains conflicting protected terminal generations for one search invocation",
            )

    advanced = set()
    for (source, size), (stop, digest) in protected.items():
        if size == len(current) and record.get("stop_rule") == stop:
            if generation is None:
                generation = terminal_generation_sha256(run, identity, base, current)
            if generation == digest:
                continue
        # The paid ledger dates a new producer. C0 registration order does not.
        early = historical_generation(
            record, current[:size], identity, base, stop, state(source), digest
        )
        if size < len(current):
            k = owners[size]
            account = accounts.get(k, {})
            require(
                k != source
                and k not in owners[:size]
                and account.get("paid_before") == size
                and account.get("entered") is not False
                and "observed_terminal" not in account
                and account.get("disposition")
                in ("measuring", "complete", "incomplete", "failed"),
                "the protected terminal generation has no authenticated subsequent paid search",
            )
            end = next(
                (i for i in range(size + 1, len(owners)) if owners[i] != k), len(owners)
            )
            # Before publication a measuring C0 receipt can still hold its zero-payment
            # entry snapshot. A finished account must agree with the actual ordered charge.
            opening_snapshot = account.get("disposition") == "measuring" and (
                account.get("paid_after", size) == size
                and account.get("paid_this_invocation", 0) == 0
            )
            require(
                k not in owners[end:]
                and (_at_paid_extent(account, k, owners[:end]) or opening_snapshot),
                "the later search receipt contradicts its paid extension of the protected terminal generation",
            )
            state(k)
            advanced.add(k)
            continue

        for k, account in accounts.items():
            if (
                k == source
                or k in owners
                or account.get("paid_before") != size
                or account.get("paid_after") != size
                or account.get("paid_this_invocation") != 0
                or account.get("entered") is False
                or "observed_terminal" in account
                or (
                    account.get("disposition")
                    not in ("measuring", "incomplete", "failed")
                    and k not in closers
                )
            ):
                continue
            funding = optimizer_settings(state(k))
            limits = funding.stop_limits()
            if funding.seed != record.get("seed") or limits != record.get(
                "stop_limits"
            ):
                continue
            if "predecessor_terminal" in account:
                prior = _predecessors(run, by_id, [k], identity, base, owners, {})
                immediate = account["predecessor_terminal"]["source_run_ids"]
                # M2 only emits a configured predecessor when the limits change.
                if source not in prior or any(
                    optimizer_settings(state(i)).stop_limits() == limits
                    for i in immediate
                ):
                    continue
            else:
                # Older closers had no own digest for M2's predecessor link. A returned
                # entry plus a configuration written under distinct new funding can
                # still date the advance when an independent reader protects the old data.
                old_evidence = accounts[source]
                cfg = (
                    read_json(
                        ordinary_path(record.folder / CONFIG_JSON, allow_missing=True)
                    )
                    or {}
                )
                legacy_reentry = (
                    "terminal_generation_sha256" not in old_evidence
                    and cfg.get("settings_sha256") == state(k)["sha256"]
                    and limits != optimizer_settings(state(source)).stop_limits()
                )
                early_reentry = early and {
                    "replay": "re-entering interrupted pre-E4 design"
                } in account.get("events", [])
                if account.get("entered") is not True or not (
                    legacy_reentry or early_reentry
                ):
                    continue
            advanced.add(k)
            break
        else:
            raise EvidenceError(
                "E3's current stop disagrees with a protected terminal generation without an authenticated later re-entry"
            )
    if not protected:
        return {}
    return {
        "historical_protected_run_ids": sorted({k for k, _ in protected}),
        "protected_generations": [
            {
                "source_run_id": source,
                "paid_rows": size,
                "stop_rule": stop,
                "generation_sha256": digest,
                "settings_sha256": states[source]["sha256"],
                "observed_by": sorted(observed.get((source, size), [])),
            }
            for (source, size), (stop, digest) in sorted(
                protected.items(), key=lambda item: (item[0][1], item[0][0])
            )
        ],
        "checked_pending_run_ids": sorted(checked_pending),
        "successor_run_ids": sorted(advanced),
        "source_settings_sha256": {k: v["sha256"] for k, v in states.items()},
    }


def terminal_basis(run, record, entries, identity, base, current):
    """Separate the original protected generation from a structurally readable history."""
    stop = record.get("stop_rule")
    owners = [r["run_id"] for r in current]
    closers = {}
    if stop is not None:
        closers = dict(
            terminal_invocation_settings(run, identity, base, stop, paid_run_ids=owners)
        )
    generation = (
        terminal_generation_sha256(run, identity, base, current) if closers else None
    )
    # A new terminal authenticates its own publication. Every prior protected generation
    # still has to match the earlier funding, immutable paid prefix and original digest.
    history = check_protected_history(
        run, record, entries, identity, base, current, closers, generation
    )
    if not closers:
        return {
            **history,
            "status": "unsealed",
            "stop_rule": stop,
            "reason": "E3 has no durable terminal stop for this generation"
            if stop is None
            else "The E3 stop has no corroborating C0 terminal receipt",
        }
    require(
        all(
            optimizer_settings(state).stop_limits() == record.get("stop_limits")
            and optimizer_settings(state).seed == record.get("seed")
            for state in closers.values()
        ),
        "the C0 closing source disagrees with E3's terminal seed or limits",
    )
    # The native terminal reader identifies the current producers and observers.
    by_id = {e["run_id"]: e for e in entries}
    signed = [
        k
        for k in closers
        if by_id[k].get("m2", {}).get("terminal_generation_sha256") == generation
    ]
    witnesses = []
    for entry in entries:
        receipt = entry.get("m2")
        if not isinstance(receipt, dict):
            continue
        proof = receipt.get("observed_terminal") or {}
        if (
            receipt.get("purpose") == "search"
            and receipt.get("search_id", entry.get("search_id")) == identity.search_id
            and receipt.get("base_case_id", entry.get("base_case_id")) == base
            and receipt.get("paid_before") == len(owners)
            and isinstance(proof, dict)
            and proof.get("generation_sha256") == generation
            and proof.get("stop_rule") == stop
            and set(proof.get("source_run_ids", [])).intersection(closers)
        ):
            witnesses.append(entry["run_id"])
    basis = {
        **history,
        "source_run_ids": sorted(closers),
        "stop_rule": stop,
        "paid_rows": len(owners),
        "source_settings_sha256": {
            **history.get("source_settings_sha256", {}),
            **{k: v["sha256"] for k, v in closers.items()},
        },
    }
    if signed or witnesses:
        return {
            "status": "sealed",
            "generation_sha256": generation,
            "sealed_by": sorted(signed),
            "observed_by": sorted(witnesses),
            **basis,
        }
    return {
        "status": "unsealed",
        "reason": "The historical C0 close identifies its funding and stop but carries no protected generation digest",
        **basis,
    }


def check_row_prefix(rows, stop, spec, identity, dropped):
    """Use E1/F1’s physical domain and paid/check lookup rules up to this observation."""
    prefix = rows[:stop]
    _checked_links(prefix, spec, identity)
    for row in prefix:
        if row["origin"] in ("init", "backbone", "densify"):
            for name in dropped:
                require(
                    row["x"][name] == spec.held[name],
                    f"row {row['eval_id']} moved held {name} during {row['origin']}",
                )


def checkpoint(run_id, index, receipt, current, phase1_ids, settings):
    """Prove the original fit population and the archive that froze the phase-3 frame."""
    require(index >= 0, "proposal index must be nonnegative")
    require(
        receipt.get("entered") is True and receipt.get("purpose") == "search",
        "the selected invocation has no entered four-phase search receipt",
    )
    before, after = receipt.get("paid_before"), receipt.get("paid_after")
    require(
        type(before) is int
        and type(after) is int
        and 0 <= before <= after <= len(current),
        "the selected invocation has no consistent paid extent",
    )
    owned = current[before:after]
    require(
        type(receipt.get("paid_this_invocation")) is int
        and receipt["paid_this_invocation"] == len(owned)
        and all(r["run_id"] == run_id for r in owned)
        and all(r["run_id"] != run_id for r in current[:before] + current[after:]),
        "C0 paid extent disagrees with the ordered search ledger",
    )
    phase1 = set(phase1_ids)
    require(
        phase1 and all(r["eval_id"] in phase1 for r in current[:before]),
        "the original phase-3 frame is unidentified: pre-existing rows outside the returned phase-1 design may have been served in phase 2",
    )
    first = next(
        (i for i, row in enumerate(owned) if row["origin"] == "densify"), len(owned)
    )
    initial = current[: before + first]
    later = owned[first:]
    require(
        all(r["origin"] == "densify" for r in later),
        "ledger interleaves phases in this invocation",
    )
    require(
        set(ids(initial))
        == phase1.union(
            r["eval_id"] for r in owned[:first] if r["origin"] == "backbone"
        ),
        "the returned phase-1 design and the original phase-3 archive disagree",
    )

    events = receipt.get("events")
    require(
        isinstance(events, list) and all(isinstance(e, dict) for e in events),
        "the selected invocation has no observed phase event record",
    )
    runs = [e for e in events if "backbone_run" in e]
    require(
        [r["backbone_run"] for r in runs] == list(range(1, 6))
        and all(type(r.get("new_rows")) is int and r["new_rows"] >= 0 for r in runs)
        and sum(r["new_rows"] for r in runs)
        == sum(r["origin"] == "backbone" for r in owned[:first]),
        "five backbone reports do not account for the original post-backbone archive",
    )
    # These are the complete dispositions of BackboneRun.completed. An unknown
    # native exit cannot establish entry to the observed phase-3 comparison.
    complete = {
        "call_limit",
        "allowance_spent",
        "solver_finished",
        "native_radius_exit_without_feasible_point",
        "hidden_failure",
    }
    require(
        all(
            type(r["backbone_run"]) is int and r.get("reason") in complete for r in runs
        )
        and not receipt.get("incomplete_subproblems")
        and not any(e.get("backbone") == "incomplete" for e in events),
        "the backbone has an incomplete or unrecognized disposition",
    )
    proposals = [e for e in events if "proposal_index" in e or "budget_miss" in e]
    require(
        not proposals or events.index(runs[-1]) < events.index(proposals[0]),
        "a recorded proposal precedes the end of the backbone",
    )
    require(index < len(proposals), f"no recorded phase-3 proposal at index {index}")
    history = list(initial)
    seen = {r["eval_id"]: r for r in history}
    fresh = 0
    for ordinal, event in enumerate(proposals[: index + 1]):
        miss = "budget_miss" in event
        key = "budget_miss" if miss else "proposal_index"
        require(
            type(event[key]) is int
            and event[key] == ordinal
            and type(event.get("seed")) is int
            and event["seed"] == stream_seed(settings.seed, "densify", ordinal),
            "proposal order or recorded densification seed disagrees with E3",
        )
        if miss:
            require(
                ordinal + 1 == len(proposals)
                and fresh == len(later)
                and "proposal_index" not in event,
                "a budget refusal is not the final observed proposal",
            )
            require(
                receipt.get("stop_rule") == "solve_budget"
                and after >= settings.solve_budget,
                "a budget refusal lacks a matching original budget stop and paid extent",
            )
            point = event.get("x")
            require(
                isinstance(point, dict)
                and not any(
                    _same_x(row["x"], Request(point, "densify").x) for row in history
                ),
                "the budget refusal names a point E1 would have served",
            )
        else:
            eid, served = event.get("eval_id"), event.get("served")
            require(
                type(eid) is int and type(served) is bool,
                "proposal lacks its returned subject or served flag",
            )
            if served:
                row = seen.get(eid)
            else:
                row = later[fresh] if fresh < len(later) else None
            require(
                row is not None and row["eval_id"] == eid,
                "proposal does not match its served or freshly paid row",
            )
            point = row["x"]
            requested = Request(point, "densify").x
            first_match = next((r for r in history if _same_x(r["x"], requested)), None)
            require(
                (served and first_match is row) or (not served and first_match is None),
                "the proposal conflicts with E1’s earliest matching paid search row",
            )
        if ordinal == index:
            return initial, history, event, point
        if not miss and not served:
            history.append(row)
            seen[eid] = row
            fresh += 1
    raise AssertionError("unreachable proposal index")


def fit_summary(rows, point, *, base, space, frame, reference, required, seed):
    import torch

    from sketch2sim.optim.engine.models import DTYPE, fit_densify_models, log_p_feasible

    models = fit_densify_models(
        rows,
        base_case_id=base,
        space=space,
        frame=frame,
        reference=reference,
        required_slacks=required,
        seed=seed,
    )
    at = torch.as_tensor(space.unit_inputs(point), dtype=DTYPE).unsqueeze(0)
    observed = [r for r in rows if converged(r)]
    train = {
        o.id: ids(r for r in observed if objective_value(r, o.id) is not None)
        for o in space.spec.objectives
    }
    train.update(
        {
            s: ids(r for r in observed if measured_scaled_slack(r, s) is not None)
            for s in space.spec.gp_slacks
        }
    )
    with torch.no_grad():
        probability = float(log_p_feasible(models.classifier, at).exp().item())
        means = {
            name: float(model.posterior(at).mean.item())
            for name, model in {**models.objectives, **models.slacks}.items()
        }
    require(
        all(math.isfinite(v) for v in [probability, *means.values()]),
        "nonfinite model prediction",
    )
    return {
        "classifier_eval_ids": ids(rows),
        "stage1_failed_eval_ids": ids(r for r in rows if not converged(r)),
        "gp_observation_eval_ids": train,
        "fitted_objectives": list(models.objectives),
        "fitted_scaled_slacks": list(models.slacks),
        "baseline_eval_ids": list(models.baseline_eval_ids),
        "models_left_out": dict(models.left_out),
        "classifier_only_reason": models.classifier_only_reason,
        "proposal_stage1_probability": probability,
        "proposal_model_means": means,
    }


def refit(
    spec,
    stored,
    settings,
    rows,
    phase1_ids,
    receipt,
    run_id,
    index,
    base,
    validate_prefix,
):
    initial, history, event, point = checkpoint(
        run_id, index, receipt, rows, phase1_ids, settings
    )
    validate_prefix(max(max(ids(history)), event.get("eval_id", 0)))
    e4 = E4Fields.from_json(stored.get("e4"))
    space = Space(
        spec,
        e4.active_variables,
        frozenset(k for k, v in e4.scaling.items() if v == "log"),
    )
    require(
        isinstance(point, dict) and point.keys() == spec.held.keys(),
        "the observed proposal lacks its full coordinates",
    )
    require(
        all(
            type(point[c.id]) in (int, float)
            and c.lower <= point[c.id] <= c.upper
            and (c.id in space.kept or point[c.id] == c.initial)
            for c in spec.candidates
        ),
        "the observed proposal violates its original physical bounds or held coordinates",
    )
    required = backbone.required_slack_ids(initial, space)
    frame = backbone.archive_frame(initial, spec.objectives, required)
    reference_data = stored.get("reference_point")
    require(
        frame is not None
        and isinstance(reference_data, dict)
        and "values" in reference_data,
        "missing phase-3 frame or phase-1 reference",
    )
    kwargs = dict(
        base=base,
        space=space,
        frame=frame,
        reference=ReferencePoint(**reference_data),
        required=required,
        seed=event["seed"],
    )
    retained = [r for r in history if r["origin"] != "screening"]
    fits = {}
    for label, training in (
        ("all_search_rows", history),
        ("without_screening_rows", retained),
    ):
        try:
            fit = fit_summary(training, point, **kwargs)
            if label == "all_search_rows":
                for key in (
                    "baseline_eval_ids",
                    "models_left_out",
                    "classifier_only_reason",
                ):
                    if key in event:
                        require(
                            fit.get(key) == event[key],
                            f"original fit disagrees with recorded {key}",
                        )
            fits[label] = {"status": "available", **fit}
        except (ValueError, RuntimeError) as error:
            fits[label] = {**missing(error), "input_eval_ids": ids(training)}
    shared = set(fits["all_search_rows"].get("proposal_model_means", {})) & set(
        fits["without_screening_rows"].get("proposal_model_means", {})
    )
    outputs = [o.id for o in spec.objectives] + list(spec.gp_slacks)
    unmatched = {
        name: {
            label: fit.get("models_left_out", {}).get(
                name, fit.get("reason", "no fitted prediction")
            )
            for label, fit in fits.items()
            if name not in fit.get("proposal_model_means", {})
        }
        for name in outputs
        if name not in shared
    }
    return {
        "status": "partial" if unmatched else "available",
        "phase": 3,
        "run_id": run_id,
        "proposal_index": index,
        "seed": event["seed"],
        "proposal_x": point,
        "returned_eval_id": event.get("eval_id"),
        "served": event.get("served"),
        "frame_eval_ids": ids(initial),
        "phase3_frame": frame.as_json(),
        "phase1_reference": reference_data,
        "model_inputs": [
            {
                "id": s,
                "lower": spec.candidate(s).lower,
                "upper": spec.candidate(s).upper,
                "scale": "log" if s in space.log else "linear",
            }
            for s in space.searched
        ],
        "excluded_screening_eval_ids": ids(
            r for r in history if r["origin"] == "screening"
        ),
        "prediction_units": "Objective means use E3’s negated normalized phase-3 coordinates. Slack means use scaled-slack units.",
        "removal_rule": "Exclude search rows with original E1 origin screening. A repeated Morris request preserves the original subject’s origin.",
        "shared_predicted_outputs": sorted(shared),
        "outputs_without_a_paired_prediction": unmatched,
        **fits,
    }


def diagnose(search_folder, run_id, proposal_index=0):
    """Read existing C0/E3 files, reconstruct screening and compare one observed fit."""
    folder = ordinary_path(Path(search_folder), directory=True)
    require(
        folder.parent.name.casefold() == "search",
        "expected runs/<study>/search/<search id>",
    )
    require_settings_sha256(folder.name)
    run = RunFolder(folder.parents[2], folder.parents[1].name)
    paths = [
        folder / n
        for n in (
            SEARCH_JSON,
            CONFIG_JSON,
            SCREENING_JSON,
            LEDGER_NAME,
            "variables.json",
        )
    ]
    paths.append(run.manifest_path)
    hashes = {path: file_digest(path) if path.exists() else None for path in paths}
    record = SearchRecord(folder)
    ledger = Ledger(folder)
    require(
        ledger.rows and not ledger.cut,
        "an intact E1 base row and complete ledger are required",
    )
    first = ledger.rows[0]
    base = first.get("base_case_id")
    variables = load_variables(ordinary_path(folder / "variables.json"))
    spec = SearchSpec.from_variables(variables)
    config = read_json(folder / CONFIG_JSON)
    require(
        config is None or isinstance(config, dict),
        "optimizer_config.json is not an object",
    )
    config = config or {}
    digest = config.get("settings_sha256", first.get("settings_sha256"))
    require_settings_sha256(digest)
    for d in {digest, *(row.get("settings_sha256") for row in ledger.rows)}:
        require_settings_sha256(d)
        path = run.state_path(d)
        hashes[path] = file_digest(path)
    settings = run.read_state(digest)
    identity = search_identity(first.get("manifest_sha256"), variables, settings)
    require(
        record.get("search_id") == identity.search_id == folder.name,
        "search ID differs from its producing sources",
    )
    verified_invocation_settings(
        run, ledger.rows, identity, base_case_id=base, settings_digests=(digest,)
    )
    checked_entries = run.read_manifest()["invocations"]
    current = search_rows(ledger.rows, base)
    basis = terminal_basis(run, record, checked_entries, identity, base, current)
    for source_sha in basis.get("source_settings_sha256", {}).values():
        source = run.state_path(source_sha)
        if source not in hashes:
            hashes[source] = file_digest(source)
    opts = optimizer_settings(settings)
    history = inspect_search_history(
        record,
        spec,
        opts,
        base_case_id=base,
        search_identity=identity,
        settings_sha256=digest,
    )
    e4 = record.get("e4")
    dropped = (
        ()
        if e4 is None
        else Space(spec, E4Fields.from_json(e4).active_variables).dropped
    )

    def validate_prefix(stop):
        check_row_prefix(ledger.rows, stop, spec, identity, dropped)

    report = {
        "terminal_evidence": basis,
        "search_id": identity.search_id,
        "base_case_id": base,
        "settings_sha256": digest,
        "search_seed": opts.seed,
        "configured_morris_r": opts.morris_r,
        "recorded_e4": record.get("e4"),
        "ledger_origins": {r["eval_id"]: r["origin"] for r in ledger.rows},
        "screening": morris_comparison(
            spec,
            opts,
            current,
            phase_complete=hashes[folder / SCREENING_JSON] is not None
            or history.phase1_complete,
            validate_prefix=validate_prefix,
        ),
    }
    try:
        matches = [e for e in checked_entries if e.get("run_id") == run_id]
        require(len(matches) == 1, "the requested C0 invocation does not exist")
        receipt = matches[0].get("m2", {})
        require(
            isinstance(receipt, dict)
            and receipt.get("search_id") == folder.name
            and receipt.get("base_case_id") == base,
            "the C0 receipt does not identify this search and base",
        )
        selected_sha = matches[0].get("settings_sha256")
        require_settings_sha256(selected_sha)
        source = run.state_path(selected_sha)
        if source not in hashes:
            hashes[source] = file_digest(source)
        selected = verified_invocation_settings(
            run, (), identity, base_case_id=base, current_run_id=run_id
        )[run_id]
        report["refit"] = refit(
            spec,
            record,
            optimizer_settings(selected),
            current,
            history.phase1_subject_ids,
            receipt,
            run_id,
            proposal_index,
            base,
            validate_prefix,
        )
        report["refit"]["settings_sha256"] = selected_sha
        source_generation = next(
            (
                g
                for g in basis.get("protected_generations", [])
                if g["source_run_id"] == run_id
            ),
            None,
        )
        report["refit"]["source_generation"] = source_generation
        if report["refit"]["status"] == "available" and (
            basis["status"] == "unsealed" or source_generation is None
        ):
            report["refit"]["status"] = "reconstructed_unsealed"
            report["refit"]["reason"] = basis.get("reason") or (
                "The selected invocation has no independently protected generation at its own funding and paid extent"
            )
    except (ValueError, RuntimeError) as error:
        report["refit"] = {
            **missing(error),
            "run_id": run_id,
            "proposal_index": proposal_index,
        }
    for comparison in report["screening"].values():
        comparison["terminal_evidence"] = basis["status"]
    for path, digest in hashes.items():
        require(
            (file_digest(path) if path.exists() else None) == digest,
            f"evidence changed during diagnosis: {path.name}",
        )
    report["source_sha256"] = {
        str(p.relative_to(run.path)): h for p, h in hashes.items()
    }
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("search_folder", type=Path)
    parser.add_argument(
        "--run-id",
        required=True,
        help="C0 search invocation that recorded the proposal",
    )
    parser.add_argument(
        "--proposal-index",
        type=int,
        default=0,
        help="zero-based index in the invocation",
    )
    args = parser.parse_args(argv)
    try:
        report = diagnose(args.search_folder, args.run_id, args.proposal_index)
    except (OSError, ValueError, KeyError, TypeError) as error:
        report = missing(error)
    print(json.dumps(report, allow_nan=False, ensure_ascii=True, indent=2))
    return (
        0
        if report.get("terminal_evidence", {}).get("status") == "sealed"
        and report.get("refit", {}).get("status") == "available"
        and all(p["status"] == "available" for p in report["screening"].values())
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(main())
