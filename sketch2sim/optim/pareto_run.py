"""Finish or re-render a nominal optimization from its own C0, E1 and E3 records.

From the repository root run
    python -m sketch2sim.optim.pareto_run runs/<name>/search/<id> --run-id <C0 invocation>

The command never creates an evaluator. It can publish the first derived F1
calibration and diagnostic or verified outputs. It cannot add a ledger row.
A separately authorized in-process caller can lend its already-owned E1 to
finish cold checks. Neither of the two existing M2 run purposes invokes this.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import re
import sys
from contextlib import ExitStack
from dataclasses import dataclass
from pathlib import Path

from .design_basis import load_json
from .engine.config import optimizer_settings
from .engine.record import SEARCH_JSON, SearchRecord
from .evaluator import LEDGER_NAME, Ledger, search_identity
from .stored_files import single_invocation, stable_reader
from .nominal_report import (
    ReportFiles,
    ReportSourcesUnavailable,
    _show,
    report_status,
    write_report,
)
from .pareto_delivery import FrontDelivery, write_front
from .pareto_verification import (
    CheckEvaluator,
    VerificationResult,
    verification_source_lock,
    verify_front,
)
from .run_folder import RunFolder, RunFolderError
from .search_evidence import ordinary_path, verified_invocation_settings
from .spec_manifest import Column, manifest_sha256, parse_manifest
from .variables import load_variables

_SHA = re.compile(r"[0-9a-f]{64}")
_FINISHED = {"verified_front", "diagnostic_no_feasible", "diagnostic_before_phase1"}


class StoredRunError(ValueError):
    """A stored invocation cannot supply the named workflow input."""


@dataclass(frozen=True)
class NominalOutcome:
    """The completed stage outputs and any remaining source or verification gaps."""

    invocation_id: str
    verification: VerificationResult
    delivery: FrontDelivery | None
    report: ReportFiles | None
    source_notes: tuple[str, ...]

    @property
    def finished(self) -> bool:
        return self.verification.status in _FINISHED and self.report is not None


def _pin(path: Path, custody: ExitStack, *, optional=False) -> Path | None:
    """Hold Windows report inputs share-read through both publications."""
    path = ordinary_path(path, allow_missing=optional)
    if optional and not path.exists():
        return None
    if os.name == "nt":
        custody.enter_context(stable_reader(path))
    return path


def _digest(value: object, source: str) -> str:
    if not isinstance(value, str) or not _SHA.fullmatch(value):
        raise StoredRunError(f"{source} must be a lowercase SHA-256 digest")
    return value


def _selected_snapshot(run, run_id, frozen, identity, base):
    selected = verified_invocation_settings(
        run, (), identity, current_run_id=run_id, base_case_id=base
    )[run_id]
    if selected["sha256"] != frozen:
        raise StoredRunError(
            "the named C0 invocation changed its frozen settings during delivery"
        )


def _unique_fields(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("duplicate field in specification edit")
    return fields


# MANIFEST_SCHEMAS §4. A bound belongs to G3's search folder, and an
# unanswered stop_with_question does not establish an applied manifest edit.
_EDIT_MEMBERS = {
    "stage_count": {"stages"},
    "feed_stage": {"feed_stage"},
    "condenser_type": {"condenser_type"},
    "pressure": {"pressure", "product_pressure", "pressure_drop", "top", "bottom"},
    "spec_type": {"specs"},
    "spec_pair_swap": {"specs"},
    "purge": {"splits", "purge_fraction"},
    "estimate": {"estimate", "estimates"},
    "recycle_estimate": {"estimate", "estimates", "tears"},
    "tolerance": {"tolerance", "tolerances"},
    "algorithm": {"algorithm"},
    "bound": set(),
    "stop_with_question": set(),
}


def _edit_fields(state, edit):
    target, op = edit.get("target"), edit["op"]
    if not isinstance(target, dict):
        raise ValueError("missing edit target")
    fields = [k for k in ("unit_id", "stream_id") if k in target]
    member = target.get("member")
    if len(fields) != 1 or not isinstance(member, str) or not member.strip():
        raise ValueError("target needs an original unit or stream and a member")
    owner = target[fields[0]]
    table = state["units" if fields[0] == "unit_id" else "streams"]
    if not isinstance(owner, str) or owner not in table:
        raise ValueError("target object is absent from the scoped manifest")
    path = member.split(".")
    if path[-1] not in _EDIT_MEMBERS[op]:
        raise ValueError(f"{op} has no supported manifest target {member}")
    record = table[owner]
    if op == "stage_count":
        if (
            fields != ["unit_id"]
            or member != "stages"
            or not isinstance(parse_manifest(state).units[owner], Column)
        ):
            raise ValueError(
                "stage_count must target the recorded column's stages member"
            )
        before, after = edit["old"], edit["new"]
        if not all(
            isinstance(v, dict) and set(v) == {"stages", "feed_stage"}
            for v in (before, after)
        ):
            raise ValueError("stage_count needs old and new stages and feed_stage")
        if not all(
            type(v[k]) is int for v in (before, after) for k in ("stages", "feed_stage")
        ) or not all(1 <= v["feed_stage"] <= v["stages"] for v in (before, after)):
            raise ValueError("stage count or feed stage is outside the column")
        return [(record, k, before[k], after[k]) for k in ("stages", "feed_stage")]
    for key in path[:-1]:
        if not isinstance(record, dict) or key not in record:
            raise ValueError("target member is absent from the scoped manifest")
        record = record[key]
    key = path[-1]
    if not isinstance(record, dict):
        raise ValueError("target member is not a keyed manifest field")
    if key not in record and op == "pressure" and key in record.get("specs", {}):
        record = record["specs"]
    return [(record, key, edit["old"], edit["new"])]


def _json_equal(a, b):
    return json.dumps(a, sort_keys=True, allow_nan=False) == json.dumps(
        b, sort_keys=True, allow_nan=False
    )


def _check_repair_guards(edit, before, after, variables):
    if edit["op"] == "spec_pair_swap":
        owner = edit["target"].get("unit_id")
        original = before.get("units", {}).get(owner, {}).get("specs")
        changed = after.get("units", {}).get(owner, {}).get("specs")
        if not all(
            isinstance(items, list) and all(isinstance(s, dict) for s in items)
            for items in (original, changed)
        ):
            raise ValueError(
                "column specification-pair membership cannot be established"
            )
        active = [s for s in changed if s.get("active") is True]
        required = [
            s
            for s in original
            if s.get("active") is True
            and (
                s.get("type") == "clmcompfracspec"
                or (
                    s.get("type") == "clmcomprecoveryspec"
                    and s.get("role") == "tunable"
                )
            )
        ]
        if any(s.get("name", "").casefold() == "reflux ratio" for s in active) or any(
            not any(
                all(
                    s.get(k) == old.get(k)
                    for k in ("name", "type", "component", "draw", "goal")
                )
                for s in active
            )
            for old in required
        ):
            raise ValueError(
                "the specification pair violates the pinned purity, recovery or reflux rule"
            )
    if edit["op"] in ("stage_count", "feed_stage"):
        owner = edit["target"].get("unit_id")
        for state in (before, after):
            unit = state.get("units", {}).get(owner, {})
            stages = unit.get("stages", {})
            count = stages.get("value")
            feed = unit.get("feed_stage", {}).get("value")
            if (
                type(feed) is not int
                or type(count) is not int
                or not 1 <= feed <= count
            ):
                raise ValueError("the declared feed stage lies outside the column")
            if edit["op"] == "stage_count":
                limits = next(
                    (
                        v
                        for v in variables.structural_tier
                        if v.id == stages.get("variable_id")
                    ),
                    None,
                )
                if limits is None or not all(
                    isinstance(v, (int, float)) for v in (limits.lower, limits.upper)
                ):
                    raise ValueError(
                        "the structural stage-count bounds are unavailable"
                    )
                if not limits.lower <= count <= limits.upper:
                    raise ValueError(
                        "the recorded stage count violates its structural bounds"
                    )


def _audit_edit(edit, current, before_bases, variables):
    """Work backwards from the gated manifest. No edit is executed or issued."""
    op = edit.get("op")
    if not isinstance(op, str) or op not in _EDIT_MEMBERS:
        raise ValueError("operation is outside the closed repair menu")
    if op in {"bound", "stop_with_question"}:
        raise ValueError(f"{op} does not establish an applied D1.2 manifest edit")
    if edit.get("author") != "D1.2":
        raise ValueError("the recorded author is not D1.2")
    before_digest = _digest(edit.get("manifest_sha256"), "the edit's before manifest")
    base = edit.get("base_case_id")
    if (
        not isinstance(base, str)
        or not base.strip()
        or (base, before_digest) not in before_bases
    ):
        raise ValueError(
            "original base and before manifest are not linked to this stored build"
        )
    if not isinstance(edit.get("reason"), str) or not edit["reason"].strip():
        raise ValueError("missing reason for edit")
    guard = edit.get("guard")
    if (
        not isinstance(guard, dict)
        or "bound_class_touched" not in guard
        or guard.get("hard_bound_violated") is not False
        or (
            guard["bound_class_touched"] is not None
            and (
                not isinstance(guard["bound_class_touched"], str)
                or guard["bound_class_touched"].strip().casefold() in {"", "hard"}
            )
        )
    ):
        raise ValueError("the recorded hard-bound guard is absent or failed")
    if op in {"stage_count", "feed_stage"} and not (
        isinstance(guard.get("structural_bounds_kept"), str)
        and guard["structural_bounds_kept"].strip()
    ):
        raise ValueError("the structural-bound guard is absent")
    if "old" not in edit or "new" not in edit or _json_equal(edit["old"], edit["new"]):
        raise ValueError("expected distinct old and proposed new values")
    outcome = edit.get("outcome")
    if outcome not in ("pass", "fail"):
        raise ValueError("missing D1.1 gate pass or fail")
    # Reconstruct the other side of the edit. A failed solver attempt still
    # needs a well-typed proposal; it leaves the physical history at 'current'.
    other = copy.deepcopy(current)
    for target, key, old, new in _edit_fields(other, edit):
        if key not in target:
            raise ValueError("target member is absent from the scoped manifest")
        observed = target[key]
        value = observed.get("value") if isinstance(observed, dict) else observed
        if type(value) in (int, float) and any(
            type(v.get("value") if isinstance(v, dict) else v) not in (int, float)
            for v in (old, new)
        ):
            raise ValueError(
                "the measured numeric target needs numeric old and proposed values"
            )
        if (
            isinstance(observed, dict)
            and "value" in observed
            and not isinstance(new, dict)
        ):
            target, key = observed, "value"
        expected = new if outcome == "pass" else old
        if not _json_equal(target[key], expected):
            raise ValueError(
                "the recorded field does not match the gated manifest history"
            )
        target[key] = old if outcome == "pass" else new
    other["manifest_sha256"] = manifest_sha256(other)
    parse_manifest(other)
    previous, proposed = (other, current) if outcome == "pass" else (current, other)
    if previous["manifest_sha256"] != before_digest:
        raise ValueError(
            "the recorded values do not reconstruct the before-manifest SHA-256"
        )
    _check_repair_guards(edit, previous, proposed, variables)
    if outcome == "fail":
        return current, "D1.1 recorded a failed attempt; the prior manifest is retained"
    return (
        previous,
        "D1.1 recorded a pass; the before and after manifests match the stored history",
    )


def _edit_records(path, final, before_bases, variables, notes):
    records, ids = [], {}
    with path.open("rb") as stream:
        for number, line in enumerate(stream, 1):
            item = {"line": number}
            try:
                if not line.endswith(b"\n"):
                    raise ValueError("unfinished D1.2 edit line")
                raw = json.loads(line.decode("utf-8"), object_pairs_hook=_unique_fields)
                json.dumps(raw, allow_nan=False)
                if not isinstance(raw, dict):
                    raise ValueError("expected one D1.2 edit object")
                item["record"] = raw
                edit_id = raw.get("edit_id")
                if not isinstance(edit_id, str) or not edit_id.strip():
                    raise ValueError("missing edit ID")
                ids[edit_id] = ids.get(edit_id, 0) + 1
            except (ValueError, UnicodeError, RecursionError) as error:
                item["issue"] = str(error)
            records.append(item)
    state = final
    for item in reversed(records):
        if "issue" not in item:
            raw = item["record"]
            try:
                if ids[raw["edit_id"]] != 1:
                    raise ValueError("repeated edit ID")
                state, item["disposition"] = _audit_edit(
                    raw, state, before_bases, variables
                )
            except (ValueError, TypeError) as error:
                item["issue"] = str(error)
        if "issue" in item:
            item["disposition"] = "unverified record"
            notes.append(f"D1.2 line {item['line']} unverified: {item['issue']}.")
    return [
        {"line": record["line"], "disposition": record["disposition"], **record}
        for record in records
    ]


def _edit_bindings(manifest, verification):
    """Only D1.2 C0 records at or before the verified base can attest to its edits."""
    entries = manifest["invocations"]
    producers = {row["run_id"] for row in verification.rows}
    base_writer = next(
        row["run_id"] for row in verification.rows if row["origin"] == "base"
    )

    def claims(entry, name):
        nested = entry.get("m2") or {}
        return [
            source[name]
            for source in (entry, nested)
            if isinstance(source, dict) and source.get(name) is not None
        ]

    declarations = [
        value
        for entry in entries
        if entry["run_id"] in producers
        for value in claims(entry, "base_key")
    ]
    if not declarations:
        return None, ()
    if (
        any(
            not isinstance(value, str) or not _SHA.fullmatch(value)
            for value in declarations
        )
        or len(set(declarations)) != 1
    ):
        raise StoredRunError("producing C0 base keys conflict or are malformed")
    key = declarations[0]
    known = {verification.base_case_id: {verification.identity.manifest_sha256}}
    for entry in entries:
        entry_keys = claims(entry, "base_key")
        if key in entry_keys and all(value == key for value in entry_keys):
            bases, hashes = (
                claims(entry, "base_case_id"),
                claims(entry, "manifest_sha256"),
            )
            if (
                all(isinstance(value, str) for value in bases + hashes)
                and len(set(bases)) == 1
            ):
                known.setdefault(bases[0], set()).update(hashes)
        if entry["run_id"] == base_writer:
            break
    return key, tuple(
        sorted(
            (base, next(iter(pins))) for base, pins in known.items() if len(pins) == 1
        )
    )


def _edits(run, bindings, verification, variables, custody, notes):
    key, before_bases = bindings
    if key is None:
        notes.append(
            "D1.2 edits unavailable: no producing C0 invocation records the base key "
            "for base/<base key>/spec_edits.jsonl."
        )
        return None
    base_folder = run.path / "base" / key
    path = _pin(base_folder / "spec_edits.jsonl", custody, optional=True)
    if path is None:
        notes.append(
            f"D1.2 edits unavailable: base/{key}/spec_edits.jsonl was not published."
        )
        return None
    gated = _pin(base_folder / "spec_manifest.json", custody, optional=True)
    if gated is None:
        notes.append(
            f"D1.2 edits unavailable: base/{key}/spec_manifest.json is required."
        )
        return None
    actual = load_json(gated)
    if parse_manifest(actual).manifest_sha256 != verification.identity.manifest_sha256:
        notes.append(
            "D1.2 edits unavailable: the stored build has a different gated manifest."
        )
        return None
    return _edit_records(path, actual, before_bases, variables, notes)


def _report_inputs(run, manifest, verification, settings, variables, custody):
    notes = []
    validate_records = None
    try:
        bindings = _edit_bindings(manifest, verification)
        edits = _edits(run, bindings, verification, variables, custody, notes)
        if edits is not None:

            def validate_records():
                if _edit_bindings(run.read_manifest(), verification) != bindings:
                    raise StoredRunError(
                        "the C0 attribution for the earlier D1.2 edits changed"
                    )
    except (OSError, ValueError, RecursionError) as error:
        notes.append(f"D1.2 edits unavailable: {error}.")
        edits = None
    objects = {"spec_edits": edits}
    answer = settings.get("run", {}).get("answers_file")
    if isinstance(answer, dict) and "value" in answer and answer["value"] in (None, ""):
        objects["unused_answers"] = ()
    else:
        objects["unused_answers"] = None
        notes.append(
            "Unused answers unavailable: the selected C0 snapshot does not establish "
            "a blank answers_file and the answer-application stage has no stored "
            "unused-answer result. An input file alone cannot prove a disposition."
        )
    return objects, tuple(notes), validate_records


def _estimate_note(folder: Path, published_report: bytes) -> str:
    """Keep F2's assessment and the original class spelling from its immutable receipt."""
    report = published_report.decode("utf-8")
    section = report.partition("\n### Cost estimate and prices\n\n")[2]
    assessment, _, remainder = section.partition("\n\n")
    if not assessment:
        return "See the cost estimate and prices in F2's basis_sheet.md."
    table = remainder.partition("\n\n")[0]
    rows = dict(
        row[2:-2].split(" | ", 1)
        for row in table.splitlines()
        if row.startswith("| ") and row.endswith(" |") and " | " in row[2:-2]
    )
    fields = ("Estimate class", "Lower accuracy bound (%)", "Upper accuracy bound (%)")
    if not all(field in rows for field in fields):
        return assessment
    category, low, high = (rows[field] for field in fields)
    if category == low == high == "unavailable":
        return f"Estimate class and accuracy band unavailable. {assessment}"

    link = re.search(
        r"^\[Full scenario matrix and evidence hashes\]\("
        r"report_evidence/w9/reports/([0-9a-f]{64})\.json\)$",
        report,
        re.MULTILINE,
    )
    if link is None:
        return assessment
    pin = link.group(1)
    try:
        receipt = ordinary_path(
            folder / "report_evidence" / "w9" / "reports" / f"{pin}.json"
        )
        data = receipt.read_bytes()
    except (ValueError, OSError):
        return assessment
    if hashlib.sha256(data).hexdigest() != pin:
        return assessment

    # W11 escaped punctuation and folded whitespace for display. Read the same
    # estimate F2 archived, so a literal entity or backslash survives in JSON.
    estimate = json.loads(data)["estimate_basis"] or {}
    category = _show(estimate.get("estimate_class", estimate.get("class")))
    return (
        f"{assessment} F2 gives the class as {category} and the accuracy bounds (%) "
        f"as {low} to {high}."
    )


BENCH_REPORT_LEFT_OUT = (
    "F2's bench report left out: a base made by the chain takes the chain report and "
    "loads no bench module (amendment 19, 19.3, D3)"
)
"""The note of an outcome whose caller asked for no bench report."""


def finish_nominal_search(
    search_folder: str | os.PathLike,
    *,
    run_id: str,
    evaluator: CheckEvaluator | None = None,
    bench_report: bool = True,
) -> NominalOutcome:
    """Join the stopped E3 search to F1, F2 and the existing W9 evidence reader.

    ``bench_report`` False (A-S1, amendment 19, 19.3, D3) leaves F2's bench report out:
    F1's front and its delivery only, the outcome's report None and its notes saying so.
    The caller writes the chain report of a base made by the chain instead, and no bench
    module (the bench report's sources and scenario evidence, which register the bench
    costing) is loaded, so the search keeps its label to the chain report.

    Select a frozen C0 presentation invocation explicitly. Its run folder is
    inferred from the search directory. Historical base and manifest identity
    come from the E1 base row, including for an aggregate-only search.json.

    Supplying E1 is an explicit request for necessary cold verify calls under
    a separate run-plan approval. The port must own the selected invocation.
    Omitting it always costs zero solves, even on a first, incomplete delivery.
    """
    folder = ordinary_path(Path(search_folder), directory=True)
    if folder.parent.name.casefold() != "search":
        raise StoredRunError("expected runs/<name>/search/<search id>")
    _digest(folder.name, "the search directory name")
    run = RunFolder(folder.parents[2], folder.parents[1].name)
    with ExitStack() as custody:
        ordinary_path(run.manifest_path)
        manifest = run.read_manifest()
        invocation = single_invocation(manifest, run_id)
        frozen = _digest(
            invocation.get("settings_sha256"), "the C0 invocation settings_sha256"
        )
        _pin(run.state_path(frozen), custody)
        settings = run.read_state(frozen)
        if not isinstance(settings, dict) or settings.get("sha256") != frozen:
            raise StoredRunError(
                f"unreadable C0 frozen settings: {run.state_path(frozen)}"
            )
        if evaluator is not None and (evaluator.run_id, evaluator.settings_sha256) != (
            run_id,
            frozen,
        ):
            raise StoredRunError("the supplied E1 belongs to a different C0 invocation")

        with verification_source_lock(folder, evaluator):
            ordinary_path(folder / SEARCH_JSON)
            record = SearchRecord(folder)
            variables = load_variables(ordinary_path(folder / "variables.json"))
            ordinary_path(folder / LEDGER_NAME)
            rows = Ledger(folder).rows
            if not rows or rows[0].get("origin") != "base":
                raise StoredRunError("the E1 ledger has no producing base row")
            base = rows[0].get("base_case_id")
            manifest_sha = _digest(
                rows[0].get("manifest_sha256"), "the E1 base row's manifest_sha256"
            )

            # A report-only snapshot need not have an E1 row. Any explicit
            # search/base attribution in the selected C0 record must still agree.
            identity = search_identity(manifest_sha, variables, settings)
            _selected_snapshot(run, run_id, frozen, identity, base)
            if record.get("stop_rule") is not None and (
                record.get("stop_limits") != optimizer_settings(settings).stop_limits()
            ):
                raise StoredRunError(
                    "the selected C0 stop limits differ from the recorded E3 stop. "
                    "E3 must re-enter under its own run authorization before F1/F2."
                )

        verification = verify_front(
            record,
            variables,
            settings,
            base_case_id=base,
            manifest_sha256=manifest_sha,
            evaluator=evaluator,
            expected_stop_limits=optimizer_settings(settings).stop_limits(),
        )
        _selected_snapshot(run, run_id, frozen, identity, base)
        if verification.status == "search_incomplete":
            return NominalOutcome(
                run_id,
                verification,
                None,
                None,
                (
                    "E3 has no terminal stop for this generation. No F1 or F2 delivery was published.",
                ),
            )

        # Membership uses measured objectives. A missing E2 breakdown prevents
        # publication of that member's costed delivery, without erasing the check.
        missing_costs = []
        for point in verification.front:
            breakdown = point.verify.get("e2_breakdown")
            for field in ("capex_by_unit_MUSD", "prices_used"):
                if not isinstance(breakdown, dict) or field not in breakdown:
                    missing_costs.append(
                        f"Verified subject {point.subject['eval_id']} lacks "
                        f"e2_breakdown.{field} in reporting row {point.verify['eval_id']}."
                    )
        if missing_costs:
            return NominalOutcome(
                run_id, verification, None, None, tuple(missing_costs)
            )

        delivery = write_front(folder, verification, settings, evaluator=evaluator)
        _selected_snapshot(run, run_id, frozen, identity, base)
        inputs, notes, validate_edits = _report_inputs(
            run, run.read_manifest(), verification, settings, variables, custody
        )
        if not bench_report:
            return NominalOutcome(
                run_id, verification, delivery, None, notes + (BENCH_REPORT_LEFT_OUT,)
            )
        published_report = b""

        def validate_and_read_report():
            nonlocal published_report
            if validate_edits is not None:
                validate_edits()
            # F2 calls its validator again after installing the outputs, while
            # holding the publication lock. Keep that invocation's final bytes.
            view = ordinary_path(folder / "report.md", allow_missing=True)
            published_report = view.read_bytes() if view.is_file() else b""

        try:
            report = write_report(
                folder,
                verification,
                delivery,
                settings=settings,
                variables=variables,
                publication_owner=evaluator,
                presentation_run_id=run_id,
                design_basis=None,
                register=None,
                validate_run_records=validate_and_read_report,
                **inputs,
            )
        except ReportSourcesUnavailable as error:
            report = None
            notes += tuple(error.issues)
        else:
            notes += (_estimate_note(folder, published_report),)
        _selected_snapshot(run, run_id, frozen, identity, base)
        return NominalOutcome(run_id, verification, delivery, report, notes)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Deliver F1/F2 from stored nominal evidence at zero solves."
    )
    parser.add_argument(
        "search_folder", type=Path, help="runs/<name>/search/<search id>"
    )
    parser.add_argument(
        "--run-id",
        required=True,
        help="C0 invocation whose presentation settings to use",
    )
    args = parser.parse_args(argv)
    # This command writes F2's bench report: a bench tool (amendment 38, 38.2 (ii)). E1's
    # search label comes from the costing registered in the process when an identity is
    # computed (amendment 19, 19.3, D2), and the bench report's modules register the bench
    # costing on their first import. So they are loaded before the first identity, as a
    # bench search registers the costing before its first row; else the report would load
    # them after F1's identity and refuse its own.
    from . import scenario_run  # noqa: F401  (with scenario_evidence and the bench costing)

    try:
        outcome = finish_nominal_search(args.search_folder, run_id=args.run_id)
    except (ValueError, OSError, RunFolderError) as error:
        print(f"Stored nominal delivery failed: {error}", file=sys.stderr)
        return 2
    print(
        json.dumps(
            {
                "run_id": outcome.invocation_id,
                "search_id": outcome.verification.search_id,
                "verification": outcome.verification.status,
                "verified_points": len(outcome.verification.front),
                "front": str(args.search_folder / "pareto_front.json")
                if outcome.delivery
                else None,
                "report": str(outcome.report.report) if outcome.report else None,
                "stored_report_status": report_status(
                    args.search_folder, presentation_run_id=args.run_id
                ).status,
                "source_notes": outcome.source_notes,
                "finished": outcome.finished,
            },
            ensure_ascii=True,
        )
    )
    return 0 if outcome.finished else 1


if __name__ == "__main__":
    raise SystemExit(main())
