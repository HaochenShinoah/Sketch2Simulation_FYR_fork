"""Stage ``accept``, its second command: the reviewer agent comments on the checker's
result and never decides.

``ACCEPTANCE.md`` section 4, point 4, and line M7; ``STRUCTURE.md`` 4.7 and 5 (amendment
10; brief B-S2, task 3). Stage ``accept`` starts this command after the checker, whenever
``accept/<run_id>/acceptance.json`` exists. The reviewer reads that file, the counts by
origin of the values in the build stage's write log (code counts them), the choices of
the basis block and the last status report of the build stage, and writes only
``accept/<run_id>/review.json``. No code reads ``review.json`` to decide anything: the
report and ``record_check`` print its counts as line M7 (status ``info``).

The answer is a list of remarks, each ``about`` (a check id or an object name of the
inputs), ``kind`` (``note`` or ``concern``) and ``text``. Code checks: the schema; that
``about`` exists in the inputs; that every number in a text is a number of the inputs
(A3's number check, ``a3_tradeoff.numbers_in`` and ``matches``); at most
:data:`MAX_REMARKS`, none twice. The labelled fallback is no remarks: ``review.json``
then carries ``source`` ``fallback`` and the harness's reason.

The inputs are the files that the checker named: the write log and the basis block must
hash to ``acceptance.json``'s ``inputs`` (a mismatch is a refused input). A bench check
(hashes null) has no write log and no basis block; the reviewer then sees neither.

Exit codes (``spec_loop`` numbers): 0 ``review.json`` is written, with remarks or with the
fallback; 2 a refused input (no ``acceptance.json``, a ``review.json`` already there, an
input that does not hash to the checker's record); 8 an error of this code. The stage's
exit code is the checker's, whatever this command returns.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import traceback
from collections import Counter
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from sketch2sim.optim.run_folder import write_json_atomic

from ._harness import AgentContext, AgentOutcome, run_agent
from .a3_tradeoff import matches, numbers_in

AGENT = "reviewer"
REVIEW_FORMAT = "b-s2-review-1"
ACCEPTANCE_FORMAT = "s2s-acceptance-1"
SCHEMA_NAME = "reviewer_remarks"
INSTRUCTIONS = Path(__file__).with_name("instructions") / "reviewer.md"
ACCEPT_DIR, LOOP_DIR, BASIS_DIR = "accept", "loop", "basis"
ACCEPTANCE_FILE, REVIEW_FILE = "acceptance.json", "review.json"
WRITE_LOG, ROUNDS = "write_log.jsonl", "rounds.jsonl"
BASIS_BLOCK = "basis_block.json"
EXIT = {"ok": 0, "refused": 2, "error": 8}

KINDS = ("note", "concern")
MAX_REMARKS = 12
MAX_TEXT = 600
MAX_NAME = 80
"""A string of the inputs that may stand as ``about``: at most this long."""

CHECK_KEYS = ("blocking", "accepted", "converged_only", "benchmark", "gate", "searchable")
"""The parts of ``acceptance.json`` that the agent sees (no hashes, paths or times)."""
VERDICT_IDS = ("accepted", "converged_only", "searchable", "gate")


class ReviewInputError(ValueError):
    """An input of the reviewer is missing or does not fit the checker's record: exit 2."""


def _sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _load(path: Path, what: str) -> Any:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ReviewInputError(f"{what}: {error}") from error


def _lines(path: Path, what: str) -> list[dict[str, Any]]:
    out = []
    try:
        text = Path(path).read_text(encoding="utf-8")
    except OSError as error:
        raise ReviewInputError(f"{what}: {error}") from error
    for number, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        try:
            record = json.loads(line)
        except ValueError as error:
            raise ReviewInputError(f"{what} line {number}: not JSON ({error})") from error
        if not isinstance(record, dict):
            raise ReviewInputError(f"{what} line {number}: not an object")
        out.append(record)
    return out


# -- the inputs ----------------------------------------------------------------------------


@dataclass(frozen=True)
class ReviewInputs:
    """What the reviewer reads, with where it came from."""

    run_id: str
    out_dir: Path
    acceptance: Mapping[str, Any]
    origin_counts: Mapping[str, int] | None
    choices: Sequence[Mapping[str, Any]] | None
    report: Mapping[str, Any] | None
    record: Mapping[str, Any]  # run ids and SHA-256 of every file read

    def shown(self) -> dict[str, Any]:
        """Everything the agent sees."""
        check = {k: self.acceptance.get(k) for k in CHECK_KEYS}
        inputs = self.acceptance.get("inputs") or {}
        check["inputs_check"] = inputs.get("inputs_check")
        return {
            "check": check,
            "origin_counts": dict(self.origin_counts) if self.origin_counts is not None else None,
            "choices": [
                {k: c.get(k) for k in ("what", "value", "reason", "source")} for c in self.choices
            ]
            if self.choices is not None
            else None,
            "last_report": self.report,
        }


def origin_counts(lines: Sequence[Mapping[str, Any]]) -> dict[str, int]:
    """The origin of each value in the case: per (object kind, object name, member) the
    last write-log line with ``ok`` and ``read_back_ok`` true, counted by ``source``
    (as ``handover.json``'s ``origin_counts``, ``STRUCTURE.md`` 4.8)."""
    last: dict[tuple[str, str, str], str] = {}
    for line in lines:
        if line.get("ok") is True and line.get("read_back_ok") is True:
            key = (str(line.get("object_kind")), str(line.get("object_name")), str(line.get("member")))
            last[key] = str(line.get("source"))
    return dict(sorted(Counter(last.values()).items()))


def _accept_run(run_folder: Path, run_id: str | None) -> Path:
    accept = run_folder / ACCEPT_DIR
    if run_id is not None:
        folder = accept / run_id
        if not (folder / ACCEPTANCE_FILE).is_file():
            raise ReviewInputError(f"no {ACCEPTANCE_FILE} in {folder}")
        return folder
    runs = sorted(
        (p for p in accept.iterdir() if (p / ACCEPTANCE_FILE).is_file()) if accept.is_dir() else (),
        key=lambda p: p.name,
        reverse=True,
    )
    if not runs:
        raise ReviewInputError(f"no {ACCEPTANCE_FILE} under {accept}")
    return runs[0]


def _hashed(path: Path, expected: Any, what: str) -> bool:
    """Whether the checker named the file (its hash is not null); refuses a file that is
    missing or hashes otherwise."""
    if expected is None:
        return False
    if not path.is_file():
        raise ReviewInputError(f"{what} {path} is missing; the checker read it")
    if _sha256(path) != expected:
        raise ReviewInputError(f"{what} {path} differs from the file that the checker read")
    return True


def load_review_inputs(run_folder: Path, run_id: str | None = None) -> ReviewInputs:
    """The reviewer's inputs from the chain's run folder (``ACCEPTANCE.md`` section 4,
    point 4)."""
    run = Path(run_folder)
    out_dir = _accept_run(run, run_id)
    if (out_dir / REVIEW_FILE).exists():
        raise ReviewInputError(f"{out_dir / REVIEW_FILE} exists: the reviewer runs once per check")
    acceptance_path = out_dir / ACCEPTANCE_FILE
    acceptance = _load(acceptance_path, ACCEPTANCE_FILE)
    if not isinstance(acceptance, Mapping) or acceptance.get("format") != ACCEPTANCE_FORMAT:
        raise ReviewInputError(f"{acceptance_path}: not of format {ACCEPTANCE_FORMAT}")
    inputs = acceptance.get("inputs") or {}
    build = inputs.get("build_run_id")
    record: dict[str, Any] = {
        "accept_run_id": out_dir.name,
        "acceptance_sha256": _sha256(acceptance_path),
        "build_run_id": build,
        "write_log_sha256": None,
        "rounds_sha256": None,
        "basis_run_id": None,
        "basis_block_sha256": None,
    }
    counts = None
    report = None
    if isinstance(build, str) and build:
        loop = run / LOOP_DIR / build
        log = loop / WRITE_LOG
        if _hashed(log, inputs.get("write_log_sha256"), "the write log"):
            counts = origin_counts(_lines(log, WRITE_LOG))
            record["write_log_sha256"] = inputs.get("write_log_sha256")
        rounds = loop / ROUNDS
        if rounds.is_file():
            lines = _lines(rounds, ROUNDS)
            reports = [line["report"] for line in lines if isinstance(line.get("report"), Mapping)]
            report = dict(reports[-1]) if reports else None
            record["rounds_sha256"] = _sha256(rounds)
    choices = None
    expected = inputs.get("basis_block_sha256")
    if expected is not None:
        blocks = sorted((run / BASIS_DIR).glob(f"*/{BASIS_BLOCK}"), reverse=True)
        found = next((b for b in blocks if _sha256(b) == expected), None)
        if found is None:
            raise ReviewInputError("no basis block hashes to the one that the checker read")
        block = _load(found, BASIS_BLOCK)
        choices = [c for c in block.get("choices") or [] if isinstance(c, Mapping)]
        record["basis_run_id"] = found.parent.name
        record["basis_block_sha256"] = expected
    return ReviewInputs(out_dir.name, out_dir, acceptance, counts, choices, report, record)


# -- what may be written ---------------------------------------------------------------------


def _walk(value: Any) -> Iterator[Any]:
    yield value
    if isinstance(value, Mapping):
        for key, sub in value.items():
            yield key
            yield from _walk(sub)
    elif isinstance(value, list):
        for sub in value:
            yield from _walk(sub)


def check_ids(inputs: ReviewInputs) -> list[str]:
    """The ids of the checker's lines and verdicts."""
    ids = [str(b.get("id")) for key in ("blocking", "benchmark") for b in inputs.acceptance.get(key) or [] if isinstance(b, Mapping)]
    return [*ids, *VERDICT_IDS]


def known_names(inputs: ReviewInputs) -> set[str]:
    """What ``about`` may name: a check id, or a string of the inputs (a key or a short
    value: an object, a stream, a choice)."""
    names = set(check_ids(inputs))
    for item in _walk(inputs.shown()):
        if isinstance(item, str) and 0 < len(item) <= MAX_NAME:
            names.add(item)
    return names


def known_numbers(inputs: ReviewInputs) -> list[float]:
    """Every number of the inputs: the numbers of the JSON, and the numbers written in its
    texts."""
    out: list[float] = []
    for item in _walk(inputs.shown()):
        if isinstance(item, bool):
            continue
        if isinstance(item, (int, float)):
            out.append(float(item))
        elif isinstance(item, str):
            for written in numbers_in(item):
                try:
                    out.append(float(written.replace(",", "").replace("−", "-")))
                except ValueError:
                    continue
    return out


def check_answer(answer: Mapping[str, Any], inputs: ReviewInputs) -> tuple[list[dict[str, Any]] | None, list[str]]:
    """The remarks, checked in code, or the problems."""
    names = known_names(inputs)
    numbers = known_numbers(inputs)
    remarks = list(answer.get("remarks") or [])
    problems: list[str] = []
    if len(remarks) > MAX_REMARKS:
        problems.append(f"at most {MAX_REMARKS} remarks, not {len(remarks)}")
    seen: set[tuple[str, str]] = set()
    out = []
    for i, item in enumerate(remarks, start=1):
        about = str(item.get("about") or "").strip()
        kind = item.get("kind")
        text = " ".join(str(item.get("text") or "").split())
        where = f"remark {i}"
        if about not in names:
            problems.append(f"{where}: 'about' {about!r} is no check id and no name of the inputs")
        if kind not in KINDS:
            problems.append(f"{where}: kind must be note or concern, not {kind!r}")
        if not text:
            problems.append(f"{where}: the text is empty")
        elif len(text) > MAX_TEXT:
            problems.append(f"{where}: the text is longer than {MAX_TEXT} characters")
        for written in numbers_in(text):
            if not any(matches(written, value) for value in numbers):
                problems.append(f"{where}: the number {written} is not a number of the inputs")
        if (about, text) in seen:
            problems.append(f"{where}: the same remark twice")
        seen.add((about, text))
        out.append({"about": about, "kind": kind, "text": text})
    if problems:
        return None, problems
    return out, []


SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "remarks": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "about": {"type": "string"},
                    "kind": {"type": "string", "enum": list(KINDS)},
                    "text": {"type": "string"},
                },
                "required": ["about", "kind", "text"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["remarks"],
    "additionalProperties": False,
}


def system_prompt() -> str:
    return INSTRUCTIONS.read_text(encoding="utf-8")


def user_prompt(inputs: ReviewInputs) -> str:
    shown = inputs.shown()
    lines = [
        "The checker's result (acceptance.json, without its hashes, paths and times):",
        json.dumps(shown["check"], ensure_ascii=False, indent=1),
        "",
        "Values written into the case, by origin (the last accepted write of each value):",
        json.dumps(shown["origin_counts"], ensure_ascii=False)
        if shown["origin_counts"] is not None
        else "none: this check had no write log (a bench check)",
        "",
        "The choices of the basis stage:",
        json.dumps(shown["choices"], ensure_ascii=False, indent=1)
        if shown["choices"] is not None
        else "none: this check had no basis block (a bench check)",
        "",
        "The last status report of the build stage:",
        json.dumps(shown["last_report"], ensure_ascii=False, indent=1)
        if shown["last_report"] is not None
        else "none: the build stage left no status report",
        "",
        "Check ids you may write in about: " + ", ".join(check_ids(inputs)) + "; or a name exactly as the inputs hold it.",
        "Answer with your remarks (an empty list when there is nothing to say).",
    ]
    return "\n".join(lines)


# -- the review ---------------------------------------------------------------------------------


@dataclass(frozen=True)
class ReviewResult:
    exit_code: int
    path: Path
    review: Mapping[str, Any]
    outcome: AgentOutcome


def review_record(inputs: ReviewInputs, outcome: AgentOutcome) -> dict[str, Any]:
    """``review.json`` (proposed fields; ``STRUCTURE.md`` section 12, point 14)."""
    remarks = list(outcome.value or []) if outcome.source == "llm" else []
    return {
        "format": REVIEW_FORMAT,
        "run_id": inputs.run_id,
        "call_id": outcome.call_id,
        "source": outcome.source,
        "fallback_reason": outcome.fallback_reason,
        "remarks": remarks,
        "counts": {kind + "s": sum(1 for r in remarks if r["kind"] == kind) for kind in KINDS},
        "inputs": dict(inputs.record),
    }


def run_review(
    run_folder: Path, *, ctx: AgentContext, run_id: str | None = None
) -> ReviewResult:
    """The reviewer on the check of one chain run folder: ``review.json``, with remarks
    or the labelled fallback (no remarks)."""
    inputs = load_review_inputs(run_folder, run_id)
    outcome = run_agent(
        agent=AGENT,
        ctx=ctx,
        system_prompt=system_prompt(),
        user_prompt=user_prompt(inputs),
        schema=SCHEMA,
        schema_name=SCHEMA_NAME,
        validate=lambda parsed: check_answer(parsed, inputs),
        fallback=lambda reason: [],  # the labelled fallback: no remarks
    )
    review = review_record(inputs, outcome)
    path = inputs.out_dir / REVIEW_FILE
    write_json_atomic(path, review)
    return ReviewResult(EXIT["ok"], path, review, outcome)


def main(
    argv: Sequence[str] | None = None, *, call: Callable[..., Any] | None = None
) -> int:
    """The reviewer's command. ``call`` (a fake model) is for tests only."""
    parser = argparse.ArgumentParser(
        prog="python -m sketch2sim.optim.agents.reviewer",
        description="Stage accept: the reviewer agent's remarks on the checker's result (review.json).",
    )
    parser.add_argument("--run-folder", required=True, type=Path)
    parser.add_argument("--run-id", default=None, help="the check to review (default: the latest acceptance.json)")
    parser.add_argument(
        "--live-llm",
        action="store_true",
        help="call the model (the harness also needs S2S_OPTIM_LIVE_LLM=1)",
    )
    args = parser.parse_args(argv)
    ctx = AgentContext(log_dir=args.run_folder / "agents", live=args.live_llm, call=call)
    try:
        result = run_review(args.run_folder, ctx=ctx, run_id=args.run_id)
    except ReviewInputError as error:
        print(f"reviewer: refused input: {error}", file=sys.stderr)
        return EXIT["refused"]
    except Exception as error:  # an error of this code: the stage's exit code stays the checker's
        traceback.print_exc()
        print(f"reviewer: error: {type(error).__name__}: {error}", file=sys.stderr)
        return EXIT["error"]
    counts = result.review["counts"]
    outcome = result.outcome
    print(
        f"reviewer: check {result.review['run_id']}: {counts['notes']} notes, {counts['concerns']} concerns"
        f" (M7 info); call {outcome.call_id}: source {outcome.source}"
        + (f", fallback {outcome.fallback_reason}" if outcome.fallback_reason else "")
    )
    print(f"reviewer: wrote {result.path}")
    return result.exit_code


if __name__ == "__main__":
    raise SystemExit(main())
