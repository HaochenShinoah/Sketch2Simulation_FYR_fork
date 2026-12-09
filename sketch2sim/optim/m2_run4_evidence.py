"""Reconstruct the released Run 4 comparison from its registered terminal evidence."""

from __future__ import annotations

import json
import math
import re
from collections import deque
from collections.abc import Mapping
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace

from . import basis_check, m2_regression, spec_manifest, specification
from .design_basis import parse_design_basis
from .m2_invocation import (
    MissingSource,
    checked_bytes,
    require,
    safe,
    signature,
    stable_reader,
)
from .register import parse_register

PROJECT = Path(__file__).resolve().parents[2]
DRIVER = PROJECT / "tools/hysys_probes/hysys_cs4_run4_d1.py"
DRIVER_SHA256 = "a1dca53c36df0b9119540cefc64e3f56265a2a1039533f0613f11cb09430e8f0"
D1_ROLES = {
    "d0_record": "d0",
    "completed": "case",
    "design_basis": "basis",
    "registry": "registry",
    "workbook": "workbook",
}
RUN_ID = r"[0-9]{8}T[0-9]{6}Z-[0-9a-f]{6}"
REGISTRATION = r"x2_run4_[0-9]{8}T[0-9]{9}"
UUID4 = r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}"
JOURNAL = "run4.jsonl"
D1_OUTPUTS = (
    specification.BASE_CASE_FILE,
    specification.GATED_MANIFEST_FILE,
    specification.GATE_RECORD_FILE,
    specification.D1_RECORD_FILE,
    specification.MATCH_REPORT_FILE,
    "validator_report.json",
)


@dataclass(frozen=True)
class Run4Profile:
    inputs: Mapping[str, str]
    d1_sources: Mapping[str, str]
    d1_files: Mapping[str, Path]
    register: Path
    source_manifest: Path
    completion: Path
    registration_uuid: str


@dataclass(frozen=True)
class Run4Custody:
    run_id: str
    registration: str
    observed_exit: int
    terminal_census: Mapping
    sha256: Mapping[str, str]
    profile: Run4Profile


def _released_producer():
    # Load only the registered file. Importing defines the read-only verifier;
    # neither the command entry point nor a native/process binding is called.
    try:
        with stable_reader(DRIVER) as stream:
            require(signature(stream)[0] == DRIVER_SHA256, "unreviewed Run 4 producer")
            from tools.hysys_probes import hysys_cs4_run4_d1 as producer

            require(Path(producer.__file__) == DRIVER, "unregistered Run 4 module")
            return producer
    except (OSError, ImportError) as exc:
        raise MissingSource(
            f"the released Run 4 producer is unavailable: {exc}"
        ) from exc


def verify_sources(profile):
    producer = _released_producer()
    require(
        dict(profile.d1_sources) == producer.D1_SOURCE_PINS,
        "Run 4's planner or executor pin differs from the released profile",
    )
    try:
        producer.require_d1_sources()
        producer.require_session_source()
        producer.LIVE_PROFILE.check_live(2)
    except (producer.Refusal, OSError, AttributeError) as exc:
        raise MissingSource(f"Run 4 released material differs: {exc}") from exc
    return producer


@contextmanager
def native_custody():
    """Hold the registered paths while the frozen host audit and M2 consume them."""
    producer = _released_producer()
    output_names = D1_OUTPUTS
    m1, hosts = producer.LIVE_RUN_ROOT, producer.LIVE_LOG_ROOT
    try:
        with ExitStack() as locks:

            def hold(path, *, protected=False):
                locks.enter_context(producer.hold_identity(path, protected=protected))

            claim_path = producer.attempt_path()
            hold(claim_path)
            claim = producer.verified_receipt(claim_path)
            batch = safe(Path(claim["log_dir"]))
            require(
                batch.parent == hosts
                and re.fullmatch(REGISTRATION, batch.name)
                and re.fullmatch(UUID4, claim["registration_uuid"])
                and claim["script_sha256"] == DRIVER_SHA256,
                "invalid registered Run 4 host or released script",
            )
            for name in (
                "registration.json",
                "preflight.json",
                "stdout.txt",
                "stderr.txt",
                "verified_closeout.json",
                "closeout.json",
                "host_finish.json",
                "owner_exit.json",
                "publication_observation.json",
                "protocol/summary.json",
                "protocol/run4.jsonl",
            ):
                hold(batch / name)
            commits = list(batch.glob("owner_commit_*"))
            require(len(commits) == 1, "Run 4 needs one closed owner publication")
            hold(commits[0])
            proof = producer.verified_receipt(batch / "verified_closeout.json")
            require(
                type(proof["child_exit"]) is int and proof["child_exit"] == 0,
                "only a completed Run 4 child exit 0 can supply the M2 base",
            )
            protocol = batch / "protocol"
            summary = json.loads(
                checked_bytes(protocol / "summary.json", proof["summary_sha256"])
            )
            rid = summary["run_id"]
            require(
                isinstance(rid, str) and re.fullmatch(RUN_ID, rid),
                "invalid Run 4 D1 ID",
            )
            directory = m1 / "d1" / rid
            inputs = {
                name: producer.ROOT / path for name, path in producer.FILES.items()
            }
            for name, path in inputs.items():
                hold(path, protected=name in producer.ORACLES)
            for path in (
                DRIVER,
                producer.SESSION_SOURCE,
                producer.sp.__file__,
                producer.sx.__file__,
                producer.DEFAULT_ORACLE_COPY,
                batch / "probe16_cs4_oracle.json",
                m1 / "run4/probe16_cs4_oracle.json",
                *(directory / name for name in output_names),
            ):
                hold(path)
            result = producer.check_owner_outcome()
            require(
                result["verified"] is True
                and result["purpose_met"] is True
                and type(result["child_exit"]) is int
                and result["child_exit"] == 0
                and result["registration_uuid"] == claim["registration_uuid"]
                and Path(result["log_dir"]) == batch,
                "the final Run 4 owner publication does not attest to acceptance",
            )
            fingerprints = proof["evidence_files"]
            preflight = producer.verified_receipt(batch / "preflight.json")
            require(
                preflight["source_copy"]
                == fingerprints[str(producer.DEFAULT_ORACLE_COPY)]
                and producer.clear_census(preflight["census"])
                and preflight["inputs"] == producer.PINS
                and preflight["session_sha256"] == producer.SESSION_SOURCE_PIN,
                "Run 4 host preflight or original inputs differ from the release",
            )
            # The original host checks AC before it can create the permanent claim.
            registered = batch / "probe16_cs4_oracle.json"
            private = m1 / "run4" / registered.name
            retained = {
                name: fingerprints[str(directory / name)] for name in output_names
            }
            owner = summary["ownership"]
            require(
                owner == proof["ownership"]
                and owner["ambiguous"] is False
                and owner["dispatch_attempted"] is True
                and isinstance(owner["confirmed_owner"], list)
                and len(owner["confirmed_owner"]) == 2
                and all(type(n) is int and n > 0 for n in owner["confirmed_owner"])
                and summary["inputs_after"]["session_source_sha256"]
                == producer.SESSION_SOURCE_PIN
                and summary["inputs_after"]["oracle_copies_bound"]
                == {
                    "registered_oracle_copy": fingerprints[str(registered)],
                    "private_oracle_copy": fingerprints[str(private)],
                }
                and summary["scientific_files"]
                == summary["scientific_files_after_close"]
                == summary["retained_d1_files"]
                == retained
                and summary["unreadable_d1_files"] == {},
                "Run 4 child and host disagree on ownership, oracle copies or retained evidence",
            )
            digests = {
                name: fingerprints[str(directory / name)]["sha256"]
                for name in output_names
            }
            for name in ("summary.json", JOURNAL):
                digests[name] = fingerprints[str(protocol / name)]["sha256"]
            profile = Run4Profile(
                dict(producer.PINS),
                dict(producer.D1_SOURCE_PINS),
                {name: inputs[role] for name, role in D1_ROLES.items()},
                inputs["register"],
                inputs["manifest"],
                inputs["completion"],
                claim["registration_uuid"],
            )
            yield (
                m1,
                hosts,
                Run4Custody(
                    rid,
                    batch.name,
                    result["child_exit"],
                    proof["host_after"],
                    digests,
                    profile,
                ),
            )
    except (
        producer.Refusal,
        OSError,
        ValueError,
        TypeError,
        KeyError,
        IndexError,
        AttributeError,
    ) as exc:
        if isinstance(exc, MissingSource):
            raise
        raise MissingSource(
            f"Run 4 host custody is incomplete or inconsistent: {exc}"
        ) from exc


def _source_json(path, digest):
    return json.loads(checked_bytes(path, digest).decode("utf-8-sig"))


def oracle_inputs(profile, summary, evidence, registered, internal, emitted):
    producer = verify_sources(profile)
    require(
        evidence in ("HYSYS", "stand-in")
        and summary["inputs"] == dict(profile.inputs)
        and summary["d1_source_sha256"] == dict(profile.d1_sources)
        and summary["d1_version"] == producer.D1_RUN4_VERSION
        and type(summary["run_number"]) is int
        and summary["run_number"] == 4
        and re.fullmatch(UUID4, profile.registration_uuid)
        and summary["registration_uuid"] == profile.registration_uuid
        and summary["script_sha256"] == DRIVER_SHA256
        and summary["session_source_sha256"] == producer.SESSION_SOURCE_PIN
        and summary["watchdog_s"] == producer.LIVE_PROFILE.watchdog_s
        and Path(summary["registered_oracle_copy"]) == registered
        and Path(summary["oracle_working_copy"]) == internal,
        "Run 4 profile, UUID, source, bounds or oracle copy differs from its registration",
    )
    if evidence == "HYSYS":
        paths = {name: producer.ROOT / path for name, path in producer.FILES.items()}
        require(
            dict(profile.inputs) == producer.PINS
            and dict(profile.d1_files)
            == {name: paths[role] for name, role in D1_ROLES.items()}
            and (profile.source_manifest, profile.completion, profile.register)
            == (paths["manifest"], paths["completion"], paths["register"]),
            "unregistered native Run 4 input or path",
        )
    rest = _source_json(profile.source_manifest, profile.inputs["manifest"])
    completion = _source_json(profile.completion, profile.inputs["completion"])
    block = producer.read_block(completion)
    spec_manifest.check_completion(
        spec_manifest.parse_specification(rest),
        beds=block.beds,
        tears=block.recycles,
        energy_units=block.energy_units,
    )
    require(
        spec_manifest.canonical_json(spec_manifest.assemble(rest, completion))
        == spec_manifest.canonical_json(emitted),
        "Run 4 emitted a different assembled manifest",
    )
    digest = profile.inputs["oracle_record"]
    recorded = checked_bytes(registered, digest)
    require(
        registered != internal and checked_bytes(internal, digest) == recorded,
        "the registered and working Run 4 oracle copies differ",
    )
    doc = json.loads(recorded)
    oracle = specification.oracle_match_inputs(doc)
    require(
        not oracle.bad
        and len(oracle.readings) == 208
        and set(oracle.readings) == set(oracle.tolerances)
        and sum(t == 0 for t in oracle.tolerances.values()) == 55,
        "Run 4 requires 208 named comparisons including 55 exact values",
    )
    return oracle, producer.oracle_set_identity(doc)


def _check_validator_sources(base, plan, coverage, validator, raw_beds):
    profile = base.profile
    basis = parse_design_basis(
        _source_json(profile.d1_files["design_basis"], base.inputs["basis"])
    )
    register = parse_register(_source_json(profile.register, base.inputs["register"]))
    fractions = {"R-101": coverage["bed_void_fractions"]}
    require(
        spec_manifest.canonical_json(raw_beds)
        == spec_manifest.canonical_json(coverage["solved_bed_reads"])
        and [row["bed"] for row in raw_beds] == [bed.hysys_name for bed in plan.beds]
        and all(
            row
            == {
                "bed": row["bed"],
                "unit": "R-101",
                "member": "VoidFraction",
                "units": "1",
                "raw": fractions["R-101"][row["bed"]],
            }
            and type(row["raw"]) in (int, float)
            and row["raw"]
            == base.record["objects"][row["bed"]]["reads"]["VoidFraction"]
            for row in raw_beds
        )
        and fractions == spec_manifest.void_fractions(plan.spec)
        and coverage["rate_basis"] == basis.reaction("HDA").kinetics.rate_basis
        and not basis_check.rate_basis_mismatches(
            basis.reaction("HDA").kinetics, fractions
        ),
        "Run 4 solved bed voids or rate basis disagree with D1, the journal or the manifest",
    )
    report = basis_check.Report.model_validate_json(json.dumps(validator))
    baseline = basis_check.validate(
        basis,
        register,
        void_fractions=fractions,
        d0_record=_source_json(profile.d1_files["d0_record"], base.inputs["d0"]),
    )
    unchecked = {(n.entry, n.what, n.reason) for n in report.not_checked}
    require(
        set(report.checks) == {e.id for e in register.entries}
        and unchecked <= {(n.entry, n.what, n.reason) for n in baseline.not_checked},
        "Run 4 validator entries or unchecked reasons lack supporting sources",
    )
    for name, items in report.checks.items():
        accepted = {i.trigger for i in baseline.checks[name] if i.status == "accepted"}
        require(
            items
            and all(
                i.status == "passed"
                or (i.status == "accepted" and i.trigger in accepted)
                or (
                    i.status == "not_checked"
                    and any(entry == name for entry, _, _ in unchecked)
                )
                for i in items
            ),
            f"Run 4 validator disposition lacks a source for {name}",
        )


class _HeldReadError(ValueError):
    """The logged COM exception, with its HRESULT from the matching D1 diagnostic."""


class _RecordedCalls:
    """Supply one released D1 reader with its next logged return, without a COM port."""

    def __init__(self, run, block, rows, *, held_diagnostics=None):
        self.run = run
        self.held_diagnostics = held_diagnostics
        self.rows = deque(rows)
        run.block = block
        run.call = self.take

    def take(self, use, _native_call, *, step="read", **context):
        name = use if isinstance(use, str) else use[-1]
        header = {"block": self.run.block, "use": name, "step": step, **context}
        require(self.rows, f"missing Run 4 call {header}")
        row = self.rows.popleft()
        if self.held_diagnostics is not None and "error" in row:
            require(
                row == {**header, "error": row["error"]}
                and step == "read"
                and name.startswith("kinetic_reaction.")
                and name.endswith(".get@after_end"),
                f"unbound error in {header}",
            )
            member = name.removeprefix("kinetic_reaction.").removesuffix(
                ".get@after_end"
            )
            diagnostic = self.held_diagnostics[context["handle"]][member]
            require(
                isinstance(diagnostic, dict)
                and isinstance(row["error"], str)
                and diagnostic.get("error") == row["error"]
                and type(diagnostic.get("hresult")) is int
                and (
                    diagnostic.get("scode") is None or type(diagnostic["scode"]) is int
                ),
                f"unbound held diagnostic for {member}",
            )
            error = _HeldReadError(row["error"])
            error.hresult = diagnostic["hresult"]
            error.excepinfo = (None, None, None, None, None, diagnostic["scode"])
            raise error
        require(
            "result" in row and row == {**header, "result": row["result"]},
            f"Run 4 call disagrees with {header}",
        )
        value = row["result"]
        if name in {
            "simulation_case.Solver.get",
            "simulation_case.Flowsheet.get",
            "simulation_case.BasisManager.get",
            "simulation_case.BasisManager.ReactionPackageManager.get",
            "column.ColumnFlowsheet.get",
            "pfr.ReactionSet.get@srk_held",
            "pfr.ReactionSet.get@first_release",
        } or name.endswith(".Item.get"):
            require(isinstance(value, str) and value, f"missing Run 4 handle {name}")
        if step == "solve":
            if name in {
                "solver.IsSolving.get",
                "column_flowsheet.SolvingStatus.get",
                "column_flowsheet.CfsConverged.get",
            }:
                require(type(value) is bool, f"invalid recorded solve flag {name}")
            elif name == "recycle.RecycleConvergence.get":
                require(type(value) is int, f"invalid recorded recycle state {value}")
        if name in {"pfr.ReactionSet.put@srk_held", "solver.CanSolve.put"}:
            require(value is None, f"unexpected Run 4 write result for {name}")
        return value

    def finish(self):
        require(not self.rows, f"extra or ambiguous Run 4 call in {self.run.block}")


def _unique_journal_fields(pairs):
    record = dict(pairs)
    require(len(record) == len(pairs), "ambiguous duplicate field in the Run 4 journal")
    return record


def _journal_sections(plan, journal):
    """Only the D1 executor owns its named blocks; later validator lookups are separate."""
    block_names = [block.name for block in plan.blocks] + ["gate", "save", "snapshot"]
    order = {name: i for i, name in enumerate(block_names)}
    stages = {name: [] for name in block_names}
    beds = []
    # Journal.block("d1") opens before run_d1. D1's calls update its outer
    # journal step, so that wrapper closes on snapshot. Validation follows.
    boundaries = (
        ("d1", "enter", {}),
        ("d1.snapshot", "end", {"outcome": "returned"}),
        ("validator", "enter", {}),
        ("validator", "end", {"outcome": "returned"}),
    )
    boundary = 0
    position = -1
    elapsed = 0.0
    for line in journal.splitlines():
        entry = json.loads(line, object_pairs_hook=_unique_journal_fields)
        stamp = entry["t_s"]
        require(
            type(stamp) in (int, float) and math.isfinite(stamp) and stamp >= elapsed,
            "invalid or out-of-order elapsed time in the Run 4 journal",
        )
        elapsed = stamp
        event, outer, row = entry["event"], entry["step"], entry["record"]
        require(event != "timeout", "an accepted Run 4 cannot include a timeout")
        if event in {"enter", "end"}:
            science = outer in {"d1", "validator"} or outer.startswith("d1.")
            if science or boundary in (1, 2, 3):
                require(
                    boundary < len(boundaries)
                    and (outer, event, row) == boundaries[boundary],
                    "missing, repeated or unsuccessful Run 4 D1 or validator boundary",
                )
                if boundary == 1:
                    require(
                        position == order["snapshot"], "D1 ended before its snapshot"
                    )
                boundary += 1
            continue
        if event == "solved_bed_void_fraction":
            require(
                boundary == 3 and outer == "validator" and position >= order["gate"],
                "misplaced solved bed",
            )
            position = len(order)
            beds.append(row)
        if event != "d1":
            require(
                not (isinstance(row, dict) and "use" in row and "block" in row),
                "mislabelled Run 4 executor call",
            )
            continue
        block, use = row["block"], row["use"]
        if block == "lookup":
            require(
                boundary == 3
                and outer == "validator"
                and position >= order["gate"]
                and not use.endswith(("@first_release", "@after_end", "@srk_held")),
                "misplaced Run 4 validator lookup",
            )
            continue
        require(
            boundary == 1
            and block in order
            and outer == f"d1.{block}"
            and order[block] >= position,
            f"misplaced or contradictory Run 4 block {block}",
        )
        if use.endswith(("@after_end", "@srk_held")):
            require(order[block] < order["release"], "held read is in a later block")
        if use.endswith("@first_release"):
            require(block == "release", "first-release read is in the wrong block")
        position = order[block]
        stages[block].append(row)
    require(boundary == len(boundaries), "incomplete Run 4 D1 or validator journal")
    return stages, beds


def _held_attachments(producer, run, record, stages):
    plan = run.plan
    pre_release = []
    for block in plan.blocks:
        if block.name == "release":
            break
        pre_release.extend(stages[block.name])
    (hold_block,) = (
        block.name
        for block in plan.blocks
        if any(isinstance(s, specification.Hold) for s in block.steps)
        and block.name in {"writes", "reaction_set"}
    )
    add = "reaction_package_manager.ReactionSets.Add.call@completed_srk"
    bounds = (
        "solver.CanSolve.put",
        "basis_manager.StartBasisChange.call",
        add,
        "basis_manager.EndBasisChange.call",
    )
    marks = [(i, row) for i, row in enumerate(pre_release) if row["use"] in bounds]
    require(
        [row["use"] for _, row in marks] == list(bounds),
        "unexpected Run 4 solver hold, basis change or set creation",
    )
    hold, start, added, end = (row for _, row in marks)
    _RecordedCalls(run, hold_block, [hold]).take(
        bounds[0], None, step="write", hold=True
    )
    _RecordedCalls(run, "reaction_set", [start]).take(bounds[1], None, step="write")
    run.set_handle = _RecordedCalls(run, "reaction_set", [added]).take(
        add, None, step="write", name=plan.set_name
    )
    require(
        isinstance(run.set_handle, str) and run.set_handle,
        "missing ReactionSets.Add handle",
    )
    _RecordedCalls(run, "reaction_set", [end]).take(bounds[3], None, step="write")

    expected = [
        (block.name, step)
        for block in plan.blocks
        for step in block.steps
        if isinstance(step, specification.BedSet)
    ]
    end_index = marks[-1][0]
    after = [i for i, r in enumerate(pre_release) if r["use"].endswith("@after_end")]
    require(
        after and end_index < after[0],
        "missing or misplaced reads after EndBasisChange",
    )
    require(
        all(
            r["use"] != "reaction_package_manager.ReactionSets.Item.get"
            for r in pre_release
        ),
        "the released held attachment used another set handle",
    )
    cursor = _RecordedCalls(
        run,
        "reaction_set",
        pre_release[end_index + 1 : after[-1] + 1],
        held_diagnostics=record["law_after_end"],
    )
    (build,) = (
        s
        for block in plan.blocks
        for s in block.steps
        if isinstance(s, specification.BuildReactionSet)
    )
    producer.sx._after_end(run, build, object())
    cursor.finish()
    for values in run.law_after_end.values():
        for observed in values.values():
            if isinstance(observed, dict) and "error" in observed:
                # _after_end names the replay exception. Its message is the original
                # complete diagnostic logged while the producing exception was live.
                observed["error"] = observed["error"].removeprefix("_HeldReadError: ")
    require(
        spec_manifest.canonical_json(run.law_after_end)
        == spec_manifest.canonical_json(record["law_after_end"]),
        "held member receipts differ from their recorded observations",
    )
    set_reads = record["objects"][plan.set_name]["reads"]
    require(
        all(
            set_reads.get(k) == v
            for k, v in run.objects[plan.set_name]["reads"].items()
        ),
        "held package or case set receipt differs from the journal",
    )
    held_use = "kinetic_reaction.ReactantStoichCoefValue.get@after_end"
    held = []
    reads = []
    for i, row in enumerate(pre_release):
        use = row["use"]
        if use == held_use:
            require(end_index < i and not reads, "misplaced held law observation")
            handle = row["handle"]
            raw = _RecordedCalls(run, "reaction_set", [row]).take(
                use, None, handle=handle
            )
            held.append((handle, raw))
        if use == "pfr.ReactionSet.put@srk_held":
            require(
                len(held) == 2 and len(reads) < len(expected) and i >= 2,
                "unexpected held bed assignment",
            )
            block, step = expected[len(reads)]
            require(step.handle == "add_handle", "wrong bed assignment handle")
            cursor = _RecordedCalls(run, block, pre_release[i - 2 : i + 3])
            run.bed_set(step)
            cursor.finish()
            saved = [
                w
                for w in record["objects"][step.bed]["writes"]
                if w["member"] == "ReactionSet"
            ]
            require(
                saved == run.objects[step.bed]["writes"],
                f"held write/read differs for {step.bed}",
            )
            reads.append(i + 1)
    seen_gets = [
        i
        for i, row in enumerate(pre_release)
        if row["use"] == "pfr.ReactionSet.get@srk_held"
    ]
    seen_names = [
        i for i, row in enumerate(pre_release) if row["use"] == "reaction_set.name.get"
    ]
    require(
        len(expected) == len(plan.beds) == len(reads)
        and seen_gets == reads
        and seen_names == [i + 1 for i in reads],
        "missing or ambiguous held bed read-backs",
    )
    return held


def _replay_observations(producer, base, plan, gate_record, journal):
    stages, beds = _journal_sections(plan, journal)
    case = base.path.parents[2] / "run4/completed.hsc"
    session = SimpleNamespace(
        case=object(), case_path=case, held=False, kill_wait_s=0, release=lambda: None
    )
    # The replay clock is inert. Each wait iteration consumes the finite journal;
    # exhaustion fails immediately. The producer never executes a supplied COM callback.
    run = producer.sx._Run(
        session, plan, None, None, lambda _s: None, lambda: 0, 0, base.path.parent
    )
    held = _held_attachments(producer, run, base.record, stages)
    cursor = _RecordedCalls(run, "release", stages["release"])
    run.release("open loop")
    observed = producer.sx._first_release_law(run)
    cursor.finish()
    require(
        run.solves[0]["polls"] == base.record["solves"][0]["polls"],
        "first-release quiescence count differs",
    )
    # The receipt serializes the very same observed values. D1 applies its approved
    # member tolerances to the plan here, and checked_match applies them to the oracle.
    require(
        spec_manifest.canonical_json(observed)
        == spec_manifest.canonical_json(base.record["observed_law"]),
        "first-release journal and observed-law receipt differ",
    )

    cursor = _RecordedCalls(run, "gate", stages["gate"])
    lookup = producer.sx.case_lookup(session, plan, _recorder=run)
    solver = producer.sx._SeenSolver(run, lambda: run.case)
    snapshot = producer.gate.read_snapshot(lookup, solver, plan.gate_inputs)
    classified = producer.gate.classify(None, snapshot, plan.gate_inputs)
    cursor.finish()
    require(
        spec_manifest.canonical_json(producer.gate.gate_record(classified, None))
        == spec_manifest.canonical_json(gate_record),
        "Run 4 stage-1 journal and gate receipt differ",
    )
    return held, beds, observed


def validate_producer(
    base, plan, summary, gate, match, validator, oracle, identity, journal
):
    producer = verify_sources(base.profile)
    require(
        plan.inputs["registry_sha256"] == producer.REGISTRY_CANONICAL_SHA256
        and base.record["inputs"]["registry_sha256"] == plan.inputs["registry_sha256"]
        and tuple(plan.since_verified) == producer.R3_VERIFIED_STARTING_HANDLES
        and base.record["law"] == plan.law.as_json()
        and all(
            specification.same_law_value(key, value, getattr(plan.law, key))
            for key, value in base.record["observed_law"]["law"].items()
        ),
        "Run 4's registry, written law or canonical provenance differs",
    )
    snapshot = match["snapshot"]
    hidden = gate["hidden"]
    require(
        set(hidden["columns"]) == {c.name for c in plan.gate_inputs.columns}
        and set(hidden["recycles"]) == set(plan.recycles) == set(snapshot["recycles"])
        and all(
            type(r["convergence"]) is int and r["convergence"] == 1
            for r in snapshot["recycles"].values()
        )
        and snapshot["components"] == list(plan.d0.component_order)
        and set(snapshot["beds"]) == {b.hysys_name for b in plan.beds}
        and set(specification.snapshot_readings(snapshot)) == set(oracle.readings)
        and specification.same_value(
            hidden["product_flow_kgmole_h"],
            snapshot["streams"][plan.gate_inputs.product.stream]["flows_kgmole_h"][
                plan.gate_inputs.product.component
            ],
        ),
        "Run 4 named snapshots or final gate disagree",
    )
    for bed in plan.beds:
        name = bed.hysys_name
        diameter = m2_regression._write(
            base.record["objects"], name, "TubeDiameterValue"
        )["read_back"]
        length = m2_regression._write(base.record["objects"], name, "TubeLengthValue")
        observed_length = snapshot["beds"][name]["L_m"]
        tubes = length["tubes"]
        require(
            all(
                m2_regression.finite(x) and x > 0
                for x in (diameter, observed_length, tubes)
            )
            and tubes == int(tubes)
            and specification.same_value(diameter, bed.diameter)
            and specification.same_value(observed_length, length["read_back"])
            and all(
                specification.same_value(
                    math.pi / 4 * diameter**2 * tubes * observed_length, v
                )
                for v in (length["volume"], snapshot["beds"][name]["V_m3"], bed.volume)
            ),
            f"Run 4 measured bed geometry disagrees for {name}",
        )
    data = SimpleNamespace(
        plan=plan,
        oracle=oracle,
        oracle_identity=identity,
        hashes=base.inputs,
        oracle_copy=Path(summary["oracle_working_copy"]),
        d0={"run_id": plan.d0.run_id},
    )
    held, beds, observed = _replay_observations(producer, base, plan, gate, journal)
    try:
        producer.checked_held_stoichiometry(
            data, base.record, SimpleNamespace(held_stoichiometry_reads=held)
        )
        repeated = producer.checked_match(
            data, {**base.record, "observed_law": observed}, match
        )
    except producer.Refusal as exc:
        raise MissingSource(f"Run 4 scientific replay failed: {exc}") from exc
    require(
        spec_manifest.canonical_json(repeated)
        == spec_manifest.canonical_json(summary["match"])
        and producer.classify_evidence(repeated, summary["validator"])
        == (producer.Exit.ACCEPTED, summary["acceptance"]),
        "Run 4 does not reproduce a complete passing comparison",
    )
    _check_validator_sources(base, plan, summary["validator"], validator, beds)
