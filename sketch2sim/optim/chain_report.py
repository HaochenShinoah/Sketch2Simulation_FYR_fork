"""A-S1's chain report and F1 of a chain run (amendment 28, 28.2, item 2, parts (i) and (ii);
amendment 29, 29.7, items 3 and 5 (a): way (a), the copies, on Haochen's word of 3 Dec 2026).

A base made by the chain takes F1 (the front's verification, its delivery and the front's
files) and the chain report, never F2's bench report. Both stood in the two modules of the
bench report, ``pareto_run.py`` and ``nominal_report.py``, which the launcher therefore
imported. This module holds copies of what they use, so that the launcher imports neither
module (part (iii): F1 and F2 of a bench base reach the launcher from the bench module, as a
hook). It holds:

- from ``pareto_run.py``: F1's part of ``finish_nominal_search``, up to its return for
  ``bench_report=False``, and the 18 names that this part reaches;
- from ``nominal_report.py``: the chain report (``CHAIN_LEFT_OUT``,
  ``chain_basis_section``, ``_removals_section`` and ``write_chain_report``) and the 40
  names that it reaches.

Each block is a copy line for line, with no reworking, made by a script from the two
modules' ``ast`` line ranges; the two modules themselves stay byte for byte.
``tests/optim/test_chain_report.py`` holds each copy equal to its original (by ``ast`` and by
its text, reading both files by their paths), holds this module to the copies and their
imports, and runs both copies on one stand-in search. F1's copy is called with
``bench_report=False`` only: F2's part of the original is not copied, so with True the copy
returns None after the delivery. This module imports neither of the two modules.
"""

from __future__ import annotations

import copy
import csv
import hashlib
import html
import io
import itertools
import json
import math
import os
import re
import shutil
import stat
import tempfile
from collections import Counter
from collections.abc import Mapping, Sequence
from contextlib import ExitStack
from dataclasses import dataclass
from pathlib import Path

from sketch2sim.optim.design_basis import load_json
from sketch2sim.optim.engine.config import optimizer_settings
from sketch2sim.optim.engine.hypervolume import hypervolume
from sketch2sim.optim.engine.record import SEARCH_JSON, SearchRecord, read_json
from sketch2sim.optim.engine.reference import measured_feasible, objective_value
from sketch2sim.optim.evaluator import (
    LEDGER_NAME,
    SEARCH_ORIGINS,
    Ledger,
    converged,
    search_identity,
)
from sketch2sim.optim.pareto_delivery import FrontDelivery, write_front
from sketch2sim.optim.pareto_verification import PRESENTATION_METRICS as METRICS
from sketch2sim.optim.pareto_verification import PROCESS_OBJECTIVES as OBJECTIVES
from sketch2sim.optim.pareto_verification import (
    CheckEvaluator,
    VerificationResult,
    verification_source_lock,
    verify_front,
)
from sketch2sim.optim.run_folder import RunFolder
from sketch2sim.optim.search_evidence import ordinary_path, verified_invocation_settings
from sketch2sim.optim.spec_manifest import Column, manifest_sha256, parse_manifest
from sketch2sim.optim.stored_files import single_invocation, stable_reader
from sketch2sim.optim.variables import load_variables


# -- copied from pareto_run.py: F1's part of finish_nominal_search and the names it reaches --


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


# -- copied from nominal_report.py: the chain report and the names it reaches -------------


LABELS = dict(
    zip(
        METRICS,
        (
            "CapEx (MUSD)",
            "OpEx (MUSD/y)",
            "CO₂e (kg/t product)",
            "Energy (GJ/t product)",
            "Product purity (mole fraction)",
        ),
        strict=True,
    )
)


PLOT = "plots/fronts.html"


class ReportError(ValueError):
    """The supplied evidence cannot be joined or published as one report."""


@dataclass(frozen=True)
class ReportFiles:
    report: Path
    basis_sheet: Path
    hv_history: Path
    plot: Path
    renderer: str


def _mapping(value):
    if isinstance(value, Mapping):
        return value
    if hasattr(value, "as_json"):
        return value.as_json()
    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json", by_alias=True, exclude_none=True)
    raise ReportError("expected a stored JSON object or its parsed model")


def _plain(v):
    return json.loads(json.dumps(v, allow_nan=False))


def _num(v):
    return v.get("value") if isinstance(v, Mapping) else v


def _number(v):
    return isinstance(v, (float, int)) and not isinstance(v, bool) and math.isfinite(v)


def _show(v):
    if v is None:
        return "unavailable"
    if isinstance(v, bool):
        return "yes" if v else "no"
    if isinstance(v, float):
        return format(v, ".12g")
    if isinstance(v, Mapping):
        return ", ".join(f"{k} = {_show(x)}" for k, x in v.items()) or "none"
    if isinstance(v, (tuple, list)):
        return ", ".join(_show(x) for x in v) or "none"
    return str(v)


def _cell(v):
    text = html.escape(" ".join(_show(v).split()), quote=False)
    for char in ("\\", "|", "[", "]", "*", "\x60", "_"):
        text = text.replace(char, "\\" + char)
    return text


def _table(columns, rows, empty="No observation is available."):
    def row(items):
        return "| " + " | ".join(_cell(v) for v in items) + " |"

    values = [row(items) for items in rows]
    return (
        "\n".join([row(columns), row(["---"] * len(columns)), *values])
        if values
        else empty
    )


def _section(title, *blocks):
    return "\n\n".join([f"## {title}", *(b for b in blocks if b)])


def _kv(mapping):
    if isinstance(mapping, Mapping):
        return _table(["Field", "Recorded value"], mapping.items(), "None recorded.")
    if isinstance(mapping, (tuple, list)):
        return _table(["Record", "Value"], enumerate(mapping, 1), "None recorded.")
    return _cell(mapping)


def _relation(a, b):
    if a == b:
        return "equal"
    if all(x <= y for x, y in zip(a, b, strict=True)):
        return "left"
    if all(x >= y for x, y in zip(a, b, strict=True)):
        return "right"
    return "incomparable"


def design_diagnostics(rows: Sequence[Mapping], base_case_id: str) -> dict:
    """Correlations and the five-to-three dominance relation on the same measured cohort."""
    import numpy as np
    from scipy.stats import rankdata

    cohort, ids, counts = [], [], Counter()
    for row in rows:
        if row.get("base_case_id") != base_case_id or row.get("origin") not in (
            "screening",
            "init",
        ):
            continue
        counts["eligible_origins"] += 1
        if not converged(row):
            counts["stage1_failed"] += 1
            continue
        values = tuple(objective_value(row, k) for k in METRICS)
        invalid_purity = values[-1] is not None and not 0 <= values[-1] <= 1
        missing = None in values
        counts["invalid_purity"] += int(invalid_purity)
        counts["missing_metric"] += int(missing)
        if invalid_purity and missing:
            counts["overlap"] += 1
        if invalid_purity or missing:
            continue
        cohort.append(values)
        ids.append(row["eval_id"])
    ranks = [rankdata(column, method="average") for column in zip(*cohort)]
    correlations = {}
    for i, j in itertools.combinations(range(len(METRICS)), 2):
        defined = len(cohort) > 1 and np.ptp(ranks[i]) and np.ptp(ranks[j])
        correlations[METRICS[i], METRICS[j]] = (
            float(np.corrcoef(ranks[i], ranks[j])[0, 1]) if defined else None
        )
    ties = Counter()
    for a, b in itertools.combinations(cohort, 2):
        full = _relation((*a[:-1], -a[-1]), (*b[:-1], -b[-1]))
        small = _relation(a[:3], b[:3])
        if {full, small} == {"left", "right"}:
            raise ReportError(
                "opposite directions under a subset of the same objectives"
            )
        ties[full, small] += 1
    return {"ids": ids, "counts": counts, "spearman": correlations, "relations": ties}


def _hv_history(rows, base, reference, required):
    values = (reference or {}).get("values")
    vector = None
    if values is not None:
        if set(values) != set(OBJECTIVES) or not all(
            _number(v) for v in values.values()
        ):
            raise ReportError(
                "frozen process reference requires three finite objectives"
            )
        vector = [values[k] for k in OBJECTIVES]
    handle = io.StringIO(newline="")
    csv_out = csv.writer(handle, lineterminator="\n")
    csv_out.writerow(("paid_search_rows", "eval_id", "origin", "hypervolume"))
    archive = []
    volume, step = 0.0, 0
    for row in rows:
        if row["base_case_id"] != base or row["origin"] not in SEARCH_ORIGINS:
            continue
        step += 1
        point = tuple(objective_value(row, k) for k in OBJECTIVES)
        if (
            vector is not None
            and measured_feasible(row, required)
            and None not in point
        ):
            inside = all(x < r for x, r in zip(point, vector, strict=True))
            if inside and not any(
                _relation(p, point) in ("equal", "left") for p in archive
            ):
                archive = [p for p in archive if _relation(point, p) != "left"]
                archive.append(point)
                volume = hypervolume(archive, vector)
        csv_out.writerow(
            (step, row["eval_id"], row["origin"], volume if vector is not None else "")
        )
    return handle.getvalue()


def _design_section(stats):
    c = stats["counts"]
    rel = stats["relations"]
    return _section(
        "Screening and initial-design diagnostics",
        f"The common cohort contains {len(stats['ids'])} of {c['eligible_origins']} current-base screening and initial-design rows. "
        f"Stage 1 failed on {c['stage1_failed']}, {c['missing_metric']} lack finite readings and {c['invalid_purity']} have purity outside [0, 1]. "
        f"{c['overlap']} of these rows have both missing data and invalid purity. "
        "Measured constraint violations are included. Purity is maximized in the five-metric diagnostic. Every other metric is minimized.",
        _table(
            ["Metric", "Metric", "Spearman ρ"],
            [(LABELS[k], LABELS[j], v) for (k, j), v in stats["spearman"].items()],
        ),
        "Constant series and cohorts with fewer than two readings have no defined rank correlation.",
        f"Removing the two report-only metrics changed {sum(v for (i, j), v in rel.items() if i != j)} of {sum(rel.values())} labelled pair relations. Left and right identify the earlier and later ledger subjects.",
        _table(
            ["Five metrics", "Three objectives", "Pair count"],
            [(a, b, v) for (a, b), v in sorted(rel.items())],
            "The cohort contains no pair to compare.",
        ),
    )


def _front_state(status):
    reasons = {
        "diagnostic_no_feasible": "The assessed search has no verified feasible design.",
        "diagnostic_before_phase1": "The search ended before phase 1 supplied a calibration and a verified front.",
        "incomplete_evidence": "A potentially feasible design has incomplete measured evidence. Feasible-set membership is unresolved.",
        "insufficient_calibration": "Insufficient measured calibration prevents a verified membership claim.",
        "estimator_sensitive": "This earlier F1 result left estimator-sensitive membership or a near-limit mark unresolved. The approved nominal estimator is nearest rank.",
        "verification_required": "At least one candidate still requires a reporting-tolerance verification.",
        "search_incomplete": "The recorded invocation has not reached a verified terminal search state.",
    }
    return reasons.get(status, "No verified front is available for this report.")


def _front_section(delivery, settings, sensitivities, variables):
    sel = delivery.selection
    econ = settings.get("economics", {})
    metrics, costs = [], []
    for point in delivery.points:
        m = point["metrics_verified"]
        d = point.get("derived") or {}
        annual = d.get("annualization") or {}
        metrics.append(
            [
                point["eval_id"],
                *(m.get(k) for k in METRICS),
                m.get("co2e_annual_t_y"),
                m.get("recovery"),
                point.get("scale_factor"),
                point.get("at_limit"),
            ]
        )
        costs.append(
            [
                point["eval_id"],
                *(
                    d.get(k)
                    for k in (
                        "capex_grassroots_MUSD",
                        "capex_annualized_MUSD_y",
                        "capex_straight_line_MUSD_y",
                        "tac_MUSD_y",
                        "tac_USD_t",
                        "implied_carbon_price_USD_tCO2e",
                    )
                ),
                annual.get("mixed_basis"),
                annual.get("price_years"),
            ]
        )
    rep = sel.get("recommended_case_id")
    choice = (
        f"The representative case is subject {rep}."
        if rep is not None
        else "A representative case is unavailable."
    )
    prices = []
    for p in econ.get("reference_carbon_prices", ()):
        usd = p.get("value_USD_t")
        if usd is None and _number(p.get("value")) and _number(p.get("fx_to_USD")):
            usd = p["value"] * p["fx_to_USD"]
        prices.append(
            [
                p.get("label"),
                p.get("value"),
                p.get("unit"),
                p.get("fx_to_USD"),
                p.get("fx_date"),
                usd,
                p.get("year"),
                p.get("basis"),
                p.get("source"),
            ]
        )
    variable_rows = [
        [
            var["id"],
            var.get("unit"),
            p["eval_id"],
            p.get("x", {}).get(var["id"]),
            var.get("lower"),
            var.get("upper"),
            var.get("provenance"),
        ]
        for var in variables.get("variables", ())
        for p in delivery.points
    ]
    return _section(
        "Verified designs",
        "Recommended subjects. "
        + _cell(delivery.recommended_ids)
        + ". "
        + choice
        + " All exact ties are retained.",
        "TAC-minimal subjects. "
        + _cell(delivery.tac_minimal_ids)
        + ". Annualization uses interest rate "
        + _cell(_num(econ.get("interest_rate")))
        + " and life "
        + _cell(_num(econ.get("n_life")))
        + " years.",
        _table(
            [
                "Subject",
                *(LABELS[k] for k in METRICS),
                "Annual CO₂e (t/y)",
                "Recovery",
                "Production scale",
                "At limit",
            ],
            metrics,
            _front_state(sel.get("status")),
        ),
        "Delivered cases hold the reference feed and reporting tolerances. Production scaling is recorded per subject.",
        "### Operating variables across verified designs\n\n"
        + _table(
            [
                "Variable",
                "Unit",
                "Subject",
                "Reference-feed value",
                "Lower",
                "Upper",
                "Source",
            ],
            variable_rows,
            "No verified operating point was delivered.",
        ),
        _table(
            [
                "Subject",
                "Grass-roots CapEx (MUSD)",
                "Annualized CapEx (MUSD/y)",
                "Straight-line charge (MUSD/y)",
                "TAC (MUSD/y)",
                "TAC (USD/t product)",
                "Implied carbon price (USD/t CO₂e avoided)",
                "Mixed basis",
                "Price years",
            ],
            costs,
            "No verified economics are available.",
        ),
        "### Workbook weights and recommendation rule\n\n"
        + _table(
            ["Objective", "Workbook weight"],
            [(LABELS.get(k, k), value) for k, value in sel["weights"].items()],
        )
        + "\n\n"
        + _cell(
            sel.get("weight_convention")
            or "This earlier delivery did not record the applied weight convention."
        ),
        "### Choice and normalization\n\n"
        + _kv(
            {
                k: v
                for k, v in sel.items()
                if k
                not in (
                    "sensitivity",
                    "carbon_by_baseline",
                    "plausibility_flags",
                    "weights",
                    "weight_convention",
                    "estimator_disclosure",
                )
            }
        ),
        "### Financing sensitivities and payback\n\n" + _kv(sensitivities),
        "### Carbon-price baselines\n\nEach price needs a reduction in CO₂e against its TAC-minimal baseline. Baselines with zero or negative avoided CO₂e have undefined prices.\n\n"
        + _table(
            ["Subject", "TAC-minimal baseline", "USD/t CO₂e avoided"],
            [
                (sub, base, amount)
                for sub, per in sel.get("carbon_by_baseline", {}).items()
                for base, amount in per.items()
            ],
        ),
        "### Workbook reference carbon prices\n\n"
        + _table(
            [
                "Reference",
                "Value",
                "Unit",
                "USD per currency unit",
                "FX date",
                "USD/t CO₂e",
                "Price year",
                "Basis",
                "Source",
            ],
            prices,
            "No reference carbon prices were supplied.",
        )
        + "\n\nUK appraisal values use the Green Book’s 3% social rate. Comparison with a private capital charge is limited. Carbon prices are comparison values.",
    )


def _constraint_diagnostic(diag):
    constraints = diag.get("constraints", {})
    rows = [
        [
            key,
            v.get("unit"),
            v.get("violation_count"),
            v.get("unknown_count"),
            v.get("stage1_failed_count"),
            v.get("best_slack"),
        ]
        for key, v in constraints.items()
    ]
    bounds = [
        (
            idx,
            entry.get("id"),
            entry.get("bound"),
            entry.get("value"),
            entry.get("unit"),
            entry.get("source"),
        )
        for idx, entries in diag.get("bound_variables", {}).items()
        for entry in entries
    ]
    return "\n\n".join(
        [
            "### Constraint diagnostics and least-violating designs",
            "Disposition. " + _cell(diag.get("reason")) + ".",
            _table(
                [
                    "Constraint",
                    "Unit",
                    "Violations",
                    "Unknown",
                    "Stage 1 failed",
                    "Best signed slack",
                ],
                rows,
                "No outcome constraint has a recorded observation.",
            ),
            "Least-violating subjects. "
            + _cell(diag.get("least_violating_eval_ids", []))
            + ". Sum of negative scaled-slack magnitudes. "
            + _cell(diag.get("least_total_violation"))
            + ".",
            _table(
                ["Subject", "Variable", "Bound", "Value", "Unit", "Source"],
                bounds,
                "No bound variable is recorded for a least-violating subject.",
            ),
        ]
    )


def _estimator_section(disclosure):
    """Disclose both classifications on exactly the cold observations delivered by F1."""
    heading = "### Nearest-rank 95th percentile and linear interpolation"
    if not disclosure:
        return (
            heading
            + "\n\nThe classification comparison is unavailable. This F1 delivery has no archived comparison of front membership and near-limit marks."
        )
    explanation = (
        "F1 uses nearest rank. For n sorted absolute paired discrepancies, the 95th percentile is the value "
        "at rank ceil(0.95 × n), counting from one. Each component requires 20 usable pairs. "
        "The linear-interpolation comparison uses the same cold observations."
    )
    components = [
        (
            kind,
            name,
            item.get("count"),
            item.get("nearest_rank"),
            item.get("linear"),
            item.get("unit"),
            item.get("physical_scale"),
            item.get("physical_unit"),
            (item.get("physical_widths") or {}).get("nearest_rank"),
            (item.get("physical_widths") or {}).get("linear"),
        )
        for kind, items in disclosure.get("components", {}).items()
        for name, item in items.items()
    ]
    changes = []
    for difference in disclosure.get("differences", ()):
        nearest, linear = difference["nearest_rank"], difference["linear"]
        changes.append(
            (
                difference["eval_id"],
                nearest.get("on_front"),
                nearest.get("disposition"),
                nearest.get("at_limit"),
                linear.get("on_front"),
                linear.get("disposition"),
                linear.get("at_limit"),
                difference.get("affected_objectives"),
                difference.get("affected_constraints"),
            )
        )
    comparison = (
        _table(
            [
                "Subject",
                "Nearest-rank front",
                "Nearest-rank disposition",
                "Nearest-rank at limit",
                "Linear front",
                "Linear disposition",
                "Linear at limit",
                "Affected objectives",
                "Affected constraints",
            ],
            changes,
            "Linear interpolation changed no front membership or near-limit mark.",
        )
        if disclosure.get("status") == "complete"
        else "The classification comparison is unavailable. F1 recorded "
        + _cell(disclosure.get("reason"))
        + "."
    )
    return "\n\n".join(
        (
            heading,
            explanation,
            _table(
                [
                    "Channel",
                    "Quantity",
                    "Usable pairs",
                    "Nearest-rank width",
                    "Linear width",
                    "Width unit",
                    "Physical scale",
                    "Physical unit",
                    "Nearest-rank physical width",
                    "Linear physical width",
                ],
                components,
                "No component widths were available.",
            ),
            comparison,
        )
    )


def _calibration_section(v, record):
    evidence = v.pair_evidence
    if not evidence:
        return "### Calibration evidence\n\nNo paired calibration is available for this verification."
    stored = record.get("epsilon_pairs")
    on_disk = stored is not None and _plain(stored) == _plain(evidence)
    custody = (
        "The complete pair evidence is stored in search.json."
        if on_disk
        else "This calculation is returned by F1. Its pair evidence has not been published to search.json."
    )
    links = evidence.get("links", ())
    failed = [r.get("subject") for r in links if r.get("status") == "failed_receipt"]
    absent = [r.get("subject") for r in links if r.get("status") == "missing_receipt"]
    channels = []
    for family, label in (("metrics", "Metric"), ("constraints", "Scaled slack")):
        for key, details in evidence.get(family, {}).items():
            channels.append(
                (
                    label,
                    LABELS.get(key, key) if family == "metrics" else key,
                    details.get("n"),
                    len(links),
                    details.get("usable_subjects", ()),
                    details.get("missing_read_subjects", ()),
                    failed,
                    absent,
                )
            )
    methods = []
    for method, comp in v.estimator_comparison.items():
        methods.append(
            (
                method,
                comp.get("initial_candidates"),
                comp.get("candidates"),
                comp.get("membership_changed"),
                comp.get("at_limit"),
                comp.get("pending"),
            )
        )
    from sketch2sim.optim.engine.feasibility import measured_scaled_slack

    source = {r["eval_id"]: r for r in v.rows}
    by_subject = {r.get("subject"): r for r in links}
    excluded = []

    def read_issue(row, key, family):
        if family == "metrics":
            raw = (row.get("metrics") or {}).get(key)
            if not _number(raw):
                return f"missing or non-finite metric ({_show(raw)})"
            if key == "purity" and not 0 <= raw <= 1:
                return f"purity outside [0, 1] ({_show(raw)})"
        else:
            gate = row.get("gate") or {}
            raw = (gate.get("slacks") or {}).get(key)
            scaled = (gate.get("scaled_slacks") or {}).get(key)
            if measured_scaled_slack(row, key) is None:
                return f"missing or inconsistent signed/scaled slack ({_show(raw)}, {_show(scaled)})"
        return "measured"

    for family in ("metrics", "constraints"):
        for key, info in evidence.get(family, {}).items():
            for idx in info.get("missing_read_subjects", ()):
                subject = source.get(idx, {})
                received = source.get(by_subject.get(idx, {}).get("check"), {})
                reasons = [read_issue(r, key, family) for r in (subject, received)]
                if reasons == ["measured", "measured"]:
                    reasons[1] = "paired difference unavailable"
                excluded.append([family, key, idx, *reasons])
    unmeasured = []
    for r in links:
        if r.get("status") != "observed":
            check = source.get(r.get("check"), {})
            unmeasured.append(
                (
                    r.get("subject"),
                    r.get("check"),
                    r.get("status"),
                    (check.get("gate") or {}).get("failure_label"),
                )
            )
    return "\n\n".join(
        [
            "### Calibration evidence",
            custody,
            f"Estimator. {_cell(evidence.get('estimator'))}. Percentile. {_cell(evidence.get('percentile'))}. "
            f"Minimum usable pairs per channel. {_cell(evidence.get('minimum_usable'))}. Slack difference. {_cell(evidence.get('slack_difference'))}.",
            _table(
                [
                    "Channel",
                    "Quantity",
                    "Usable pairs",
                    "Eligible subjects",
                    "Usable subject IDs",
                    "Missing or invalid reading IDs",
                    "Failed receipt IDs",
                    "Missing receipt IDs",
                ],
                channels,
            ),
            _table(
                [
                    "Subject",
                    "Comparison row",
                    "Receipt disposition",
                    "Recorded stage-1 failure",
                ],
                unmeasured,
                "Every listed subject has a successful comparison receipt.",
            ),
            _table(
                [
                    "Excluded channel",
                    "Quantity",
                    "Subject",
                    "Search reading",
                    "Reporting reading",
                ],
                excluded,
                "No observed pair has an excluded channel reading.",
            ),
            "Nearest rank governs current nominal membership. Linear interpolation supplies the required comparison. "
            "The higher convention, when recorded, is an additional sensitivity.",
            _table(
                [
                    "Estimator convention",
                    "Initial candidates",
                    "Candidates after verification",
                    "Changed membership",
                    "Near-limit outcomes by subject",
                    "Pending verifies",
                ],
                methods,
                "The evidence does not support a comparison of estimator conventions.",
            ),
            "A missing objective, constraint reading or calibration prevents a feasibility or front claim where it can affect the result. "
            "A measured empty feasible set is reported only when F1 establishes that outcome.",
        ]
    )


def _engineering_section(verification):
    carbon, methods, costs, net_values = [], [], [], []
    categories = (
        ("utility_cost_by_unit_MUSD_y", "Utility cost"),
        ("raw_material_cost_MUSD_y", "Feed cost"),
        ("credit_MUSD_y", "Fuel or by-product credit"),
    )
    for point in verification.front:
        idx = point.subject["eval_id"]
        row = point.verify
        breakdown = row.get("e2_breakdown") or {}
        flux = breakdown.get("co2e_kg_h") or {}
        flags = row.get("e2_flags") or {}
        m = row.get("metrics") or {}
        carbon.append(
            (
                idx,
                flux.get("scope1_fired"),
                flux.get("scope1_steam"),
                flux.get("scope2"),
                flux.get("process"),
                flux.get("purge_combustion"),
                m.get("co2e_kg_t"),
                m.get("co2e_annual_t_y"),
            )
        )
        methods.append(
            (
                idx,
                flags.get("co2e_kg_t"),
                flags.get("purge_combustion"),
                flags.get("opex_MUSD_y"),
                breakdown.get("prices_used"),
            )
        )
        totals = []
        for code, label in categories:
            readings = breakdown.get(code)
            total = None
            if isinstance(readings, Mapping) and all(
                _number(v) for v in readings.values()
            ):
                try:
                    total = math.fsum(readings.values())
                except OverflowError:
                    pass
            totals.append(total)
            if not isinstance(readings, Mapping):
                costs.append((idx, label, "unavailable", None))
            elif readings:
                costs.extend(
                    (idx, label, stream, cost) for stream, cost in readings.items()
                )
            else:
                costs.append((idx, label, "no entry recorded", None))
        net = None
        if all(value is not None for value in totals):
            try:
                net = math.fsum([totals[0], totals[1], -totals[2]])
            except OverflowError:
                pass
        net_values.append([idx, *totals, net, m.get("opex_MUSD_y")])
    return _section(
        "Verified carbon and operating-cost breakdowns",
        "Flow rates are those of the verified, production-scaled E2 calculation. Process CO₂ is the flowsheet contribution. "
        "The purge figure is conditional complete-oxidation potential and is excluded from the nominal scope 1 + 2 objective.",
        _table(
            [
                "Subject",
                "Scope 1 fired (kg CO₂e/h)",
                "Scope 1 steam (kg CO₂e/h)",
                "Scope 2 electricity (kg CO₂e/h)",
                "Process CO₂ (kg/h)",
                "Conditional purge-combustion potential (kg CO₂/h)",
                "Nominal CO₂e (kg/t product)",
                "Annual CO₂e (t/y)",
            ],
            carbon,
            "No verified emissions breakdown was delivered.",
        ),
        "E2 subtracts fuel and by-product credits from utility and feed costs. OpEx can therefore be negative when the credited value exceeds those costs. "
        "A missing breakdown leaves that explanation unconfirmed for the affected subject.",
        _table(
            [
                "Subject",
                "Utility total (MUSD/y)",
                "Feed total (MUSD/y)",
                "Credits (MUSD/y)",
                "Utility + feed − credits (MUSD/y)",
                "Verified OpEx (MUSD/y)",
            ],
            net_values,
            "No complete verified operating-cost balance was delivered.",
        ),
        _table(
            [
                "Subject",
                "Verified E2 cost term",
                "Unit or stream",
                "Recorded amount (MUSD/y)",
            ],
            costs,
            "No verified operating-cost breakdown was delivered.",
        ),
        _table(
            [
                "Subject",
                "Carbon method and qualifications",
                "Purge method and qualifications",
                "OpEx flags",
                "Price rows used",
            ],
            methods,
            "No verified method flags were delivered.",
        ),
    )


def _verification_section(v, delivery, record):
    by_id = {p.subject["eval_id"]: p for p in v.front}
    diag = v.diagnostic
    slack_rows = []
    constraint_components = (
        (delivery.selection.get("estimator_disclosure") or {})
        .get("components", {})
        .get("constraints", {})
    )
    for check in v.rows:
        if (
            check.get("origin") != "verify"
            or check.get("base_case_id") != v.base_case_id
        ):
            continue
        gate = check.get("gate") or {}
        for name, signed in (gate.get("slacks") or {}).items():
            component = constraint_components.get(name, {})
            physical = v.epsilon_g_units.get(name) or {}
            slack_rows.append(
                (
                    check.get("verifies"),
                    check.get("eval_id"),
                    name,
                    signed,
                    physical.get("unit") or component.get("physical_unit"),
                    (gate.get("scaled_slacks") or {}).get(name),
                    v.epsilon_g.get(name),
                    physical.get("value"),
                )
            )
    summary = []
    for p in delivery.points:
        idx = p["eval_id"]
        detail = p.get("verification") or {}
        summary.append(
            [
                idx,
                by_id[idx].verify["eval_id"],
                p.get("at_limit"),
                detail.get("within_epsilon"),
                detail.get("max_diff_over_range"),
                p.get("notes"),
                p.get("hsc"),
            ]
        )
    base = next(
        (
            r
            for r in v.rows
            if r["origin"] == "base" and r["base_case_id"] == v.base_case_id
        ),
        {},
    )
    # The front counts of the launcher's summary (STRUCTURE.md 4.10; amendment 177, 177.1,
    # item 3): printed, never checked, so a failed count is named and stops nothing.
    try:
        from sketch2sim.optim.paper_log import front_counts

        counts = front_counts(
            delivery.points, v.rows, v.dispositions, v.epsilon, v.base_case_id
        )
        counted = (
            "Front counts (the fields of front.counts). Delivered points: "
            + _cell(len(delivery.points))
            + ". Outside ε, second solve against search: "
            + _cell(counts["outside_epsilon_points"])
            + " in any reported metric, "
            + _cell(counts["outside_epsilon_objective_points"])
            + " in an objective, "
            + _cell(counts["within_epsilon_unknown_points"])
            + " unknown. Not plainly dominated by another delivered point: "
            + _cell(counts["strict_front_points"])
            + ". Distinct designs: "
            + _cell(counts["distinct_designs"])
            + ". Subjects that F1 solved again: "
            + _cell(counts["resolved_subjects"])
            + ", of which not delivered: "
            + _cell(counts["resolved_not_delivered"])
            + " ("
            + _cell(counts["not_delivered_by_disposition"])
            + ")."
        )
    except Exception as error:  # noqa: BLE001 - a count never stops the report
        counted = (
            "Front counts (the fields of front.counts): not computed ("
            + _cell(f"{type(error).__name__}: {error}")
            + ")."
        )
    return _section(
        "Verification and outcomes",
        "Search identity. "
        + _cell(v.search_id)
        + ". Base case. "
        + _cell(v.base_case_id)
        + ".",
        "F1 outcome. "
        + _cell(v.status)
        + ". Phase 1 complete. "
        + _cell(v.phase1_complete)
        + ".",
        _constraint_diagnostic(diag),
        "### Base-row gate and signed slacks\n\n" + _kv(base.get("gate", {})),
        _table(
            ["Metric", "ε in metric unit"],
            [(LABELS.get(k, k), val) for k, val in v.epsilon.items()],
            "Metric tolerances are unavailable.",
        ),
        _table(
            ["Constraint", "ε_g scaled", "ε_g in engineering units", "Unit"],
            [
                (k, v.epsilon_g.get(k), a.get("value"), a.get("unit"))
                for k, a in v.epsilon_g_units.items()
            ],
            "Constraint tolerances are unavailable.",
        ),
        _estimator_section(delivery.selection.get("estimator_disclosure")),
        _table(
            [
                "Cold subject",
                "Verify row",
                "Constraint",
                "Signed slack",
                "Physical unit",
                "Scaled signed slack",
                "Nearest-rank scaled width",
                "Nearest-rank physical width",
            ],
            slack_rows,
            "No cold verification supplied a signed constraint reading.",
        ),
        _calibration_section(v, record),
        _table(
            [
                "Subject",
                "Verify row",
                "At limit",
                "Within ε",
                "Max difference / archive range",
                "Qualification",
                "Delivered case",
            ],
            summary,
            "No verified case was delivered.",
        ),
        counted,
        "Changed front membership. " + _cell(v.membership_changed) + ".",
        _table(
            ["Search subject", "F1 disposition"],
            sorted(v.dispositions.items()),
            "No subject dispositions were recorded.",
        ),
    )


def _flags_section(findings):
    return _section(
        "Plausibility checks",
        _table(
            ["Subject", "Criterion", "Input", "Evidence", "Source", "Disposition"],
            [
                [
                    row.get(k)
                    for k in (
                        "subject_eval_id",
                        "criterion",
                        "input",
                        "evidence",
                        "source",
                        "disposition",
                    )
                ]
                for row in findings
            ],
            "No verified subject was available for a plausibility check.",
        ),
    )


def _safe_script_data(v):
    return (
        json.dumps(v, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
        .replace("<", r"\u003c")
        .replace(">", r"\u003e")
        .replace("&", r"\u0026")
    )


_CHART_STYLE = """
*{box-sizing:border-box}body{font:16px system-ui,sans-serif;color:#213642;background:#fafbf9;margin:1.5rem auto;max-width:1200px;padding:0 1rem}
h1,h2{margin:.8em 0 .35em}svg{width:100%;height:auto;display:block}text{font:12px system-ui;fill:#243942}
.scenario-conventions{overflow-x:auto;margin-top:2rem}.scenario-conventions table{border-collapse:collapse;margin:1rem 0}.scenario-conventions td,.scenario-conventions th{padding:.35rem .6rem;border:1px solid #c9d4da;text-align:left}
#pairs:not(.plotly-graph-div){display:grid;grid-template-columns:1.55fr 1fr 1fr;gap:.7rem;align-items:center}figure{margin:0;background:white;border:1px solid #c9d4da}
figcaption{padding:.3em .6em;font-weight:600}#filters{display:flex;gap:.6rem;flex-wrap:wrap}fieldset{border:1px solid #bdceca;flex:1 1 10rem;min-width:9rem}input{width:100%}
@media(max-width:760px){#pairs:not(.plotly-graph-div){grid-template-columns:1fr}}
"""


_FALLBACK_SCRIPT = """
const {points,keys,labels}=JSON.parse(document.getElementById('chart-data').textContent);
const ns='http://www.w3.org/2000/svg';
function svg(parent,tag,attrs,text) {
  const el=document.createElementNS(ns,tag);
  for(const [k,v] of Object.entries(attrs)) el.setAttribute(k,String(v));
  if(text!==undefined) el.textContent=text;
  parent.appendChild(el); return el;
}
const ranges=keys.map(k=>{const vs=points.map(p=>p.values[k]).filter(Number.isFinite);return vs.length?[Math.min(...vs),Math.max(...vs)]:null;});
const bounds=ranges.map(r=>r&&[...r]), resetters=[];
function frac(v,[a,b]) {if(a===b)return .5;return Number.isFinite(b-a)?(v-a)/(b-a):(v/2-a/2)/(b/2-a/2);}
function color(v) {const t=frac(v,ranges[2]);return 'rgb('+[25+190*t,88+54*t,137-95*t].map(Math.round).join(',')+')';}
function selected(p){return keys.every((k,i)=>!ranges[i]||(bounds[i][0]===ranges[i][0]&&bounds[i][1]===ranges[i][1])||
  (Number.isFinite(p.values[k])&&p.values[k]>=bounds[i][0]&&p.values[k]<=bounds[i][1]));}
const short=v=>Number(v.toPrecision(5));
function draw(){
  const kept=points.filter(selected);
  document.getElementById('count').textContent=kept.length+' of '+points.length+' verified designs selected';
  document.getElementById('ids').textContent='Selected subjects: '+(kept.map(p=>p.id).join(', ')||'none');
  const pairs=document.getElementById('pairs');pairs.replaceChildren();
  for(const [i,j] of [[0,1],[0,2],[1,2]]){
    const fig=document.createElement('figure');pairs.appendChild(fig);
    const cap=document.createElement('figcaption');cap.textContent=labels[i]+' × '+labels[j];fig.appendChild(cap);
    const s=svg(fig,'svg',{viewBox:'0 0 360 215',role:'img','aria-label':cap.textContent});
    svg(s,'path',{d:'M53 12V177H348',stroke:'#728687',fill:'none'});
    [0,1].forEach(t=>{svg(s,'text',{x:t?345:55,y:197,'text-anchor':t?'end':'start'},short(ranges[i][t]));
                        svg(s,'text',{x:51,y:t?24:174,'text-anchor':'end'},short(ranges[j][t]));});
    for(const p of points){const x=p.values[keys[i]],y=p.values[keys[j]],c=p.values[keys[2]];
      const dot=svg(s,'circle',{cx:56+285*frac(x,ranges[i]),cy:174-155*frac(y,ranges[j]),r:5,fill:color(c),opacity:selected(p)?1:.12});
      svg(dot,'title',{},'Subject '+p.id+' · '+labels[i]+' '+x+' · '+labels[j]+' '+y+' · CO₂e '+c);
    }
  }
  const s=document.getElementById('parallel');s.replaceChildren();
  keys.forEach((k,i)=>{const x=90+i*195;
    svg(s,'line',{x1:x,x2:x,y1:30,y2:202,stroke:'#849694'});svg(s,'text',{x,y:228,'text-anchor':'middle'},labels[i]);
    if(ranges[i]){svg(s,'text',{x,y:21,'text-anchor':'middle'},short(ranges[i][1]));svg(s,'text',{x,y:196,'text-anchor':'end'},short(ranges[i][0]));}});
  for(const p of points){if(!keys.every(k=>Number.isFinite(p.values[k])))continue;
    const path=keys.map((k,i)=>(90+195*i)+','+(201-170*frac(p.values[k],ranges[i]))).join(' ');
    const line=svg(s,'polyline',{points:path,fill:'none',stroke:color(p.values[keys[2]]),'stroke-width':2,opacity:selected(p)?.85:.07});
    svg(line,'title',{},'Subject '+p.id);}
}
keys.forEach((k,i)=>{
  const f=document.createElement('fieldset'),title=document.createElement('legend');
  title.textContent=labels[i];f.appendChild(title);document.getElementById('filters').appendChild(f);
  if(!ranges[i]){f.append('Unavailable');return;}
  const sliders=[];
  for(const edge of [0,1]){
    const lab=document.createElement('label'),slider=document.createElement('input'),out=document.createElement('output');
    lab.append(edge?'Maximum ':'Minimum ',out);slider.type='range';slider.min=0;slider.max=1000;slider.value=edge?1000:0;
    slider.disabled=ranges[i][0]===ranges[i][1];lab.appendChild(slider);f.appendChild(lab);sliders.push(slider);
    function refresh(){if(edge&&+slider.value<+sliders[0].value)slider.value=sliders[0].value;
      if(!edge&&sliders[1]&&+slider.value>+sliders[1].value)slider.value=sliders[1].value;
      const t=+slider.value/1000;bounds[i][edge]=ranges[i][0]*(1-t)+ranges[i][1]*t;out.textContent=short(bounds[i][edge]);}
    refresh();slider.addEventListener('input',()=>{refresh();draw();});resetters.push(()=>{slider.value=edge?1000:0;refresh();});
  }
});
document.getElementById('reset').addEventListener('click',()=>{resetters.forEach(f=>f());draw();});draw();
"""


def _plots(points: Sequence[Mapping], *, status=None) -> tuple[str, str]:
    """Create a standalone local HTML document. No external script or style request."""
    data = []
    ids = set()
    for point in points:
        idx = point["eval_id"]
        if type(idx) is not int or idx < 1 or idx in ids:
            raise ReportError("plots need unique positive search subject IDs")
        ids.add(idx)
        values = {
            k: objective_value({"metrics": point["metrics_verified"]}, k)
            for k in METRICS
        }
        if values["purity"] is not None and not 0 <= values["purity"] <= 1:
            values["purity"] = None
        data.append({"id": point["eval_id"], "values": values})
    prefix = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Verified designs</title>"""
    header = "<style>" + _CHART_STYLE + "</style><main><h1>Verified designs</h1>"
    if not data:
        return (
            prefix
            + header
            + "<p>"
            + html.escape(_front_state(status))
            + "</p></main></html>",
            "no verified front",
        )
    colours = [p["values"][METRICS[2]] for p in data]
    if any(v is None for v in colours) or any(
        not _number(p["values"][k]) for p in data for k in OBJECTIVES
    ):
        raise ReportError("a verified point lacks a finite process objective")
    legend = f"<p>Colour represents CO₂e. The scale runs from {min(colours):.6g} to {max(colours):.6g} kg/t product.</p>"
    complete = [p for p in data if all(p["values"][k] is not None for k in METRICS)]
    coverage = f"<p>{len(complete)} of {len(data)} verified subjects have all five finite, physically valid readings for parallel coordinates.</p>"
    try:
        import plotly.graph_objects as go
        from plotly.offline import get_plotlyjs
        from plotly.subplots import make_subplots
    except ModuleNotFoundError as exc:
        if exc.name != "plotly":
            raise
        payload = _safe_script_data(
            {
                "points": data,
                "keys": list(METRICS),
                "labels": [LABELS[k] for k in METRICS],
            }
        )
        body = (
            legend
            + '<p>Offline local renderer.</p><div id="pairs"></div><h2>Parallel coordinates</h2>'
            + coverage
            + '<svg id="parallel" viewBox="0 0 960 250" role="img" aria-label="Five verified metrics"></svg>'
            "<p>Brush a metric with its two range handles to highlight the same subjects in every panel.</p>"
            '<div id="filters"></div><p><button id="reset">Reset ranges</button></p>'
            '<p id="count" aria-live="polite"></p><p id="ids"></p>'
            + f'<script type="application/json" id="chart-data">{payload}</script><script>{_FALLBACK_SCRIPT}</script>'
        )
        return (
            prefix + header + body + "</main></html>",
            "self-contained local renderer",
        )

    figure = make_subplots(
        rows=1, cols=3, column_widths=[0.46, 0.27, 0.27], horizontal_spacing=0.10
    )
    for col, (i, j) in enumerate(itertools.combinations(OBJECTIVES, 2), 1):
        figure.add_trace(
            go.Scatter(
                x=[p["values"][i] for p in data],
                y=[p["values"][j] for p in data],
                mode="markers",
                ids=[str(p["id"]) for p in data],
                customdata=[p["id"] for p in data],
                marker={"color": colours, "coloraxis": "coloraxis", "size": 9},
                hovertemplate="Subject %{customdata}<br>%{x}<br>%{y}<extra></extra>",
            ),
            row=1,
            col=col,
        )
        figure.update_xaxes(title_text=LABELS[i], row=1, col=col)
        figure.update_yaxes(title_text=LABELS[j], row=1, col=col)
    figure.update_layout(
        showlegend=False,
        coloraxis={"colorscale": "Viridis", "colorbar": {"title": "CO₂e (kg/t)"}},
        template="plotly_white",
        margin={"l": 60, "r": 70, "t": 30, "b": 70},
        height=420,
    )
    plots = figure.to_html(
        full_html=False,
        include_plotlyjs=False,
        config={"displaylogo": False},
        div_id="pairs",
    )
    if complete:
        dims = [
            dict(label=LABELS[k], values=[p["values"][k] for p in complete])
            for k in METRICS
        ]
        # Plotly's constraint brushes work on the individual axes. Equal-valued
        # dimensions stay in the trace and retain the actual measurement.
        parallels = go.Figure(
            go.Parcoords(
                ids=[str(p["id"]) for p in complete],
                dimensions=dims,
                line={
                    "color": [p["values"][METRICS[2]] for p in complete],
                    "colorscale": "Viridis",
                    "cmin": min(colours),
                    "cmax": max(colours),
                },
            )
        )
        parallels.update_layout(margin={"l": 90, "r": 90, "b": 40, "t": 65}, height=350)
        plots += parallels.to_html(
            full_html=False,
            include_plotlyjs=False,
            config={"displaylogo": False},
            div_id="parallel",
        )
    return (
        prefix
        + header
        + legend
        + "<p>Plotly offline renderer.</p>"
        + coverage
        + "<script>"
        + get_plotlyjs()
        + "</script>"
        + plots
        + "</main></html>"
    ), "Plotly (embedded offline bundle)"


def _ordinary(path: Path, *, directory: bool = False, missing: bool = False) -> bool:
    try:
        info = path.lstat()
    except FileNotFoundError:
        if missing:
            return False
        raise ReportError(f"required report path is missing: {path}") from None
    valid = (
        stat.S_ISDIR(info.st_mode)
        if directory
        else stat.S_ISREG(info.st_mode) and info.st_nlink == 1
    )
    if not valid or getattr(info, "st_file_attributes", 0) & getattr(
        stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0
    ):
        raise ReportError(
            f"expected an ordinary {'directory' if directory else 'file'}: {path}"
        )
    return True


_VIEWS = (PLOT, "hv_history.csv", "basis_sheet.md", "report.md")


_GENERATION = "report_evidence/nominal_report.json"


_OUTPUTS = {*_VIEWS, _GENERATION}


_PENDING = ".nominal-report-pending"


def _digest_file(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def _hash_or_none(path):
    return _digest_file(path) if _ordinary(path, missing=True) else None


def _retire(pending):
    # Once the directory has a fresh temporary name, a killed cleanup cannot
    # leave a half-deleted journal that the next invocation mistakes for live.
    with tempfile.TemporaryDirectory(
        dir=pending.parent, prefix=".nominal-retired-"
    ) as stage:
        os.replace(pending, Path(stage) / "retired")


def _rollback(folder):
    pending = folder / _PENDING
    if not _ordinary(pending, directory=True, missing=True):
        return
    _ordinary(pending / "bundle.json")
    changes = read_json(pending / "bundle.json")
    if not isinstance(changes, dict) or not changes or not set(changes) <= _OUTPUTS:
        raise ReportError("unrecognized unfinished F2 publication")
    restore = []
    for name, hashes in changes.items():
        target = folder / name
        if target.parent != folder:
            _ordinary(target.parent, directory=True)
        if not isinstance(hashes, list) or len(hashes) != 2:
            raise ReportError("invalid F2 publication journal")
        old, new = hashes
        current = _hash_or_none(target)
        if current == old:
            continue
        if current != new:
            raise ReportError(
                f"unfinished report target was changed externally: {name}"
            )
        backup = pending / (target.name + ".old")
        if old is not None and (_hash_or_none(backup) != old or old == new):
            raise ReportError(f"the previous report bytes cannot be proved for {name}")
        restore.append((target, backup, old))
    for target, backup, old in reversed(restore):
        if old is None:
            target.unlink()
        else:
            os.replace(backup, target)
    _retire(pending)


def _publish(folder: Path, contents: Mapping[str, str], *, validate=None) -> None:
    """Under F1's publication lock, replace report.md last and recover interrupted writes."""
    if not set(contents) <= _OUTPUTS or not contents:
        raise ReportError("unexpected nominal report output")
    _rollback(folder)
    plots = folder / "plots"
    if not _ordinary(plots, directory=True, missing=True):
        plots.mkdir()
    pending = folder / _PENDING
    with tempfile.TemporaryDirectory(dir=folder, prefix=".nominal-report-") as staging:
        directory = Path(staging) / "bundle"
        directory.mkdir()
        changes = {}
        for name, content in contents.items():
            target = ordinary_path(folder / name, allow_missing=True)
            new = directory / (target.name + ".new")
            with new.open("x", encoding="utf-8", newline="\n") as handle:
                handle.write(content.rstrip() + "\n")
                handle.flush()
                os.fsync(handle.fileno())
            old_digest = _hash_or_none(target)
            if old_digest is not None:
                shutil.copyfile(target, directory / (target.name + ".old"))
            changes[name] = [old_digest, _digest_file(new)]
        with (directory / "bundle.json").open("x", encoding="ascii") as log:
            json.dump(changes, log)
            log.flush()
            os.fsync(log.fileno())
        os.replace(directory, pending)
        try:
            if validate is not None:
                validate()
            for name, (old, new_hash) in changes.items():
                target = ordinary_path(folder / name, allow_missing=True)
                if _hash_or_none(target) != old:
                    raise ReportError(
                        f"report target changed during publication: {name}"
                    )
                if new_hash != old:
                    os.replace(pending / (target.name + ".new"), target)
            if validate is not None:
                validate()
        except BaseException:
            _rollback(folder)
            raise
        _retire(pending)


def _source_records(
    verification, delivery, folder, settings, variables, search_record, screening
):
    from sketch2sim.optim.evaluator import search_identity
    from sketch2sim.optim.settings import settings_sha256

    stored = SearchRecord(folder).data
    if search_record is not None:
        snapshot = (
            search_record.data
            if isinstance(search_record, SearchRecord)
            else search_record
        )
        if _plain(snapshot) != stored:
            raise ReportError("the supplied search record is stale")
    if (
        delivery.search_id != verification.search_id
        or stored.get("search_id") != verification.search_id
    ):
        raise ReportError("report evidence belongs to different searches")
    if delivery.base_case_id != verification.base_case_id:
        raise ReportError("front and verification have different base identities")
    if any(
        key in stored and stored[key] != observed
        for key, observed in (
            ("epsilon", verification.epsilon),
            ("epsilon_g", verification.epsilon_g),
        )
    ):
        raise ReportError("stored calibration disagrees with the current verification")
    if settings.get("sha256") != settings_sha256(settings):
        raise ReportError("resolved settings have a stale hash")
    producing = verification.identity
    if producing is None:
        raise ReportError("verification has no authenticated A11b source identity")
    identity = search_identity(producing.manifest_sha256, variables, settings)
    if identity != producing or identity.search_id != verification.search_id:
        raise ReportError(
            "answered variables and settings do not match the authenticated producing search"
        )
    for key, value in producing.as_dict().items():
        if key in stored and stored[key] != value:
            raise ReportError(
                f"stored {key} differs from the authenticated source identity"
            )
    if _plain(Ledger(folder).rows) != _plain(verification.rows):
        raise ReportError(
            "the current nominal ledger differs from the verification snapshot"
        )
    if any(
        row.get("base_case_id") != verification.base_case_id
        for row in verification.rows
    ):
        raise ReportError("foreign base in the verification snapshot")
    verified = {p.subject["eval_id"]: p for p in verification.front}
    source = {r["eval_id"]: r for r in verification.rows}
    if len(verified) != len(verification.front) or set(verified) != {
        p["eval_id"] for p in delivery.points
    }:
        raise ReportError("delivered point set differs from F1’s verified subjects")
    for point in delivery.points:
        idx = point["eval_id"]
        p = verified[idx]
        if (
            source.get(idx) != p.subject
            or source.get(p.verify["eval_id"]) != p.verify
            or p.verify.get("origin") != "verify"
            or p.verify.get("verifies") != idx
            or point["metrics_verified"] != p.verify.get("metrics")
            or point["metrics_search"] != p.subject.get("metrics")
            or set(point["at_limit"]) != set(p.at_limit)
        ):
            raise ReportError(
                f"subject {idx} does not match the current cold-verification evidence"
            )
    if delivery.selection.get("weights") != {
        k: _num(v) for k, v in settings.get("run", {}).get("weights", {}).items()
    }:
        raise ReportError("current weights require a new F1 delivery")
    stored_screening = read_json(folder / "screening.json")
    if screening is None:
        screening = stored_screening or {}
    elif _plain(screening) != (stored_screening or {}):
        raise ReportError("screening evidence differs from the stored phase-0 result")
    return stored, screening


CHAIN_LEFT_OUT: tuple[tuple[str, str], ...] = (
    (
        "Reactor shell costing comparison",
        "Left out: it reads the modelling register's shell entries, and a base made by the "
        "chain carries no modelling register.",
    ),
    (
        "Register entries of the basis",
        "Left out: a base made by the chain carries no modelling register; the agents' "
        "choices are in the base folder's hand-over note (handover.json).",
    ),
    (
        "Scenario sections",
        "Left out: they read a case's hand-written register and its scenario study, which "
        "a base made by the chain does not have.",
    ),
)
"""The sections of :func:`write_report` that only a case's hand-written files can give,
each with the one line that says why it is left out of :func:`write_chain_report`."""


def chain_basis_section(basis: Mapping, variables: Mapping) -> str:
    """The basis of a chain run, from its base folder (the hand-over note and the gate
    inputs): the label, the package and the components, the values by origin, the agents'
    choices, and the searched variables with their bounds."""
    choices = [c for c in basis.get("choices") or () if isinstance(c, Mapping)]
    rows = [
        (v.get("id"), v.get("lower"), v.get("initial"), v.get("upper"), "held" if v.get("opposed_by") == [] else "searched")
        for v in variables.get("variables") or ()
        if isinstance(v, Mapping)
    ]
    return _section(
        "Process basis",
        _kv(
            {
                "label": basis.get("label"),
                "remark": basis.get("remark"),
                "book": basis.get("book"),
                "property package": basis.get("package"),
                "components": ", ".join(map(str, basis.get("components") or ())),
            }
        ),
        "### Values by origin\n\n"
        + _table(
            ["Origin", "Values"],
            sorted((k, v) for k, v in (basis.get("origin_counts") or {}).items()),
        ),
        "### Choices of the agents\n\n"
        + _table(
            ["Choice", "Value", "Reason", "Call"],
            [(c.get("what"), c.get("value"), c.get("reason"), c.get("call_id")) for c in choices],
        ),
        "### Variables\n\n"
        + _table(["Variable", "Lower", "Base", "Upper", "Searched"], rows),
        _removals_section(basis),
    )


def _removals_section(basis: Mapping) -> str:
    """One line per unit whose drawn energy stream D0 removed with a substitution of its
    closed list (the hand-over note's ``d0_removed_energy_streams``, amendment 23, R40); a
    unit built adiabatic (a reactor built as adiabatic beds) says so."""
    title = "### Energy streams removed by D0\n\n"
    removed = basis.get("d0_removed_energy_streams")
    if not isinstance(removed, list):
        return title + (
            "Not recorded: this base's hand-over note was exported before the note named "
            "them (amendment 23)."
        )
    lines = []
    for entry in removed:
        if not isinstance(entry, Mapping):
            continue
        streams = [str(s) for s in entry.get("energy_streams") or ()]
        noun = "energy stream" if len(streams) == 1 else "energy streams"
        built = ", ".join(map(str, entry.get("to") or ())) or "its substitute"
        what = f"its drawn {noun} {', '.join(streams)} removed by D0"
        adiabatic = "built adiabatic; " if entry.get("adiabatic") is True else ""
        lines.append(f"- {entry.get('unit_id')} ({built}): {adiabatic}{what}")
    return title + ("\n".join(lines) if lines else "None: D0 removed no drawn energy stream.")


def write_chain_report(
    search_folder: str | os.PathLike,
    verification: VerificationResult,
    delivery: FrontDelivery,
    *,
    settings: Mapping,
    variables: Mapping,
    basis: Mapping,
    screening: Mapping | None = None,
    search_record: Mapping | SearchRecord | None = None,
) -> ReportFiles:
    """F2's four views for a run on a base made by the chain, without
    ``design_basis.json`` and ``modelling_register.json``: ``report.md``,
    ``basis_sheet.md``, ``hv_history.csv`` and the plots. The basis section takes the
    package, the components and the agents' choices from the base folder (``basis``, made
    by the caller from ``handover.json`` and the gate inputs); the sections of
    :data:`CHAIN_LEFT_OUT` are left out, each with one line that says why. The front, the
    verification, the flags, the engineering and design sections and the hypervolume
    history are :func:`write_report`'s own. Nothing is solved."""
    from sketch2sim.optim.pareto_delivery import (
        finance_sensitivities,
        plausibility_findings,
        presentation_lock,
    )
    from sketch2sim.optim.pareto_verification import assert_verification_current

    folder = Path(search_folder)
    _ordinary(folder, directory=True)
    settings, variables = map(_mapping, (settings, variables))
    with presentation_lock(folder, expected=delivery, verification=verification, evaluator=None):
        _rollback(folder)
        for file in ("search.json", LEDGER_NAME, "screening.json"):
            _ordinary(folder / file, missing=(file != "search.json"))
        record, screening = _source_records(
            verification, delivery, folder, settings, variables, search_record, screening
        )
        front_file = ordinary_path(folder / "pareto_front.json")
        front_pin = _digest_file(front_file)

        def validate_sources():
            assert_verification_current(folder, verification)
            if _digest_file(ordinary_path(front_file)) != front_pin:
                raise ReportError("the F1 front changed during publication")

        validate_sources()
        required = [v["id"] for v in variables.get("constraints", ()) if v.get("kind") == "outcome"]
        hv_csv = _hv_history(
            verification.rows, verification.base_case_id, record.get("reference_point"), required
        )
        diagnosis = design_diagnostics(verification.rows, verification.base_case_id)
        opening = chain_basis_section(basis, variables)
        findings = plausibility_findings(verification, variables, screening)
        flags = _flags_section(findings)
        chart, renderer = _plots(delivery.points, status=verification.status)
        diagnostic = _verification_section(verification, delivery, record)
        results = _front_section(
            delivery, settings, finance_sensitivities(delivery, settings), variables
        )
        left_out = _section(
            "Sections left out for a base made by the chain",
            "\n".join(f"- {title}. {why}" for title, why in CHAIN_LEFT_OUT),
        )
        pieces = ["# Nominal process optimization", opening]
        pieces.extend([results, diagnostic] if delivery.points else [diagnostic, results])
        pieces.extend(
            (
                flags,
                _engineering_section(verification),
                _design_section(diagnosis),
                _section(
                    "Hypervolume and plots",
                    "The CSV has one row per paid search evaluation. Each value uses the "
                    "feasible archive and the frozen reference in native objective units. "
                    "A missing reference leaves the value blank. Frozen reference and rule.\n\n"
                    + _kv(record.get("reference_point")),
                    "[Hypervolume history](hv_history.csv) · [Verified-front plots](plots/fronts.html)\n\nRenderer. "
                    + renderer
                    + ".",
                ),
                left_out,
            )
        )
        contents = {
            PLOT: chart,
            "hv_history.csv": hv_csv,
            "basis_sheet.md": "# Process design basis\n\n" + opening + "\n\n" + flags,
            "report.md": "\n\n".join(pieces),
        }
        _publish(folder, contents, validate=validate_sources)
    return ReportFiles(
        folder / "report.md",
        folder / "basis_sheet.md",
        folder / "hv_history.csv",
        folder / PLOT,
        renderer,
    )
