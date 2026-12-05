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
``about`` exists in the inputs; that a remark about a blocking line that failed is a
``concern`` (:func:`failed_blocking`); that every number in a text is a number of the inputs
(A3's number check, ``a3_tradeoff.numbers_in`` and ``matches``); at most
:data:`MAX_REMARKS`, none twice. The labelled fallback is no remarks: ``review.json``
then carries ``source`` ``fallback`` and the harness's reason, or ``agent_error`` when
the harness refused the call before any try (a pin that differs, for example).

The inputs are the files that the checker named: the write log and the basis block must
hash to ``acceptance.json``'s ``inputs`` (a mismatch is a refused input). A bench check
(hashes null) has no write log and no basis block; the reviewer then sees neither.

The handbook cards (``briefs/HANDBOOK_RAG_2026-12-04.md``, section 5, step 3, with the words
of amendment 123 under its table), only when the switch names the reviewer (``--cards
reviewer``): code finds the D0 record as it finds the basis block, the newest
``d0/*/d0_record.json`` whose SHA-256 is ``acceptance.json``'s ``inputs.d0_record_sha256``,
reads the HYSYS types of its ``structure_operations`` (A1's ``operations_of``) and asks the
harness's retrieval once, with the queries of K-S1's ``reviewer_queries`` (one per unit kind,
the decision ``review``: every topic of the kind that a wired agent decides; amendment 125,
125.6). A record that is missing, unnamed or does not hash, or that does not read, gives no
query and no card, never a refused input.
``ReviewInputs.cards`` then holds the cards shown (their prompt fields only), so their numbers
and number words count as those of the inputs through ``shown()``; the card block, the one
place where the cards are printed, comes into the user prompt after the last status report,
and ``instructions/reviewer_cards.md`` after ``reviewer.md``; where a card is shown, each remark
of a per-call schema carries ``cards`` (an enum of the ids shown). ``review.json``'s ``inputs``
then name the D0 record and the card file. A failed retrieval, or an exception of what follows
it (the tool's helpers, the block, the schema; the call site's own try), gives a call with no
card block and no field ``cards`` whose record names the error's class. With the switch left
out, ``shown()``, the prompts, the schema and ``review.json`` are as before.

Exit codes (``spec_loop`` numbers): 0 ``review.json`` is written, with remarks or with the
fallback; 2 a refused input (no ``acceptance.json``, a ``review.json`` already there, an
input that does not hash to the checker's record); 8 an error of this code. The stage's
exit code is the checker's, whatever this command returns.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import re
import sys
import traceback
from collections import Counter
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from sketch2sim.optim.run_folder import write_json_atomic

from ._harness import (
    AGENT_ERROR,
    WIRED_CARD_AGENTS,
    AgentContext,
    AgentOutcome,
    LiveCallRefused,
    card_inputs,
    card_switch,
    cards_field,
    cards_on,
    failed_retrieval,
    named_cards,
    record_agent_error,
    retrieve_cards,
    run_agent,
    wall_clock,
    with_card_lines,
    with_card_lines_where_read,
)
from .a3_tradeoff import matches, numbers_in

AGENT = "reviewer"
REVIEW_FORMAT = "s2s-review-1"
ACCEPTANCE_FORMAT = "s2s-acceptance-1"
SCHEMA_NAME = "reviewer_remarks"
INSTRUCTIONS = Path(__file__).with_name("instructions") / "reviewer.md"
CARD_INSTRUCTIONS = Path(__file__).with_name("instructions") / "reviewer_cards.md"
"""The card lines of the reviewer's system prompt, added only when its cards are on (the
page, section 4, item 3)."""
ACCEPT_DIR, LOOP_DIR, BASIS_DIR, D0_DIR = "accept", "loop", "basis", "d0"
ACCEPTANCE_FILE, REVIEW_FILE = "acceptance.json", "review.json"
WRITE_LOG, ROUNDS = "write_log.jsonl", "rounds.jsonl"
BASIS_BLOCK, D0_RECORD = "basis_block.json", "d0_record.json"
EXIT = {"ok": 0, "refused": 2, "error": 8}

KINDS = ("note", "concern")
MAX_REMARKS = 12
MAX_TEXT = 600
MAX_NAME = 80
"""A string of the inputs that may stand as ``about``: at most this long."""

CHECK_KEYS = ("blocking", "accepted", "converged_only", "benchmark", "gate", "searchable")
"""The parts of ``acceptance.json`` that the agent sees (no hashes, paths or times)."""
VERDICT_IDS = ("accepted", "converged_only", "searchable", "gate")

REVIEW_BUDGET_S = 780.0
"""The wall budget of the reviewer's call (``run_agent``'s ``budget_s``). Stage ``accept``
gives the reviewer's command a cap of its own (the chain command's), and three tries of the
pin's deadline could fill it; with this budget no try starts that could not end inside
13 minutes, so the labelled fallback and the call record are written before such a cap. With
the cards on, the time of the retrieval (its embedding call) comes out of this budget."""

NUMBER_WORDS = re.compile(
    r"(?i)\b(zero|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen"
    r"|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy"
    r"|eighty|ninety|hundreds?|thousands?|millions?|dozens?|twice|thrice)\b"
)
"""A number written in words, which the check of the digits cannot test: refused, so that
the next try writes it in digits. The word "one" is allowed: it is also a pronoun."""

RUN_ID = re.compile(r"^[0-9A-Za-z][0-9A-Za-z_.-]{0,79}$")
"""A run id: one folder name under ``accept/``, never a path."""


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
    proposer_counts: Mapping[str, int] | None = None
    cards: Sequence[Mapping[str, Any]] | None = None
    """The cards shown, each with K-S1's prompt fields only (no query, stage or score); None
    while the reviewer's cards are off, a list (possibly empty) only when they are on."""

    def shown(self) -> dict[str, Any]:
        """Everything the agent sees. The key ``cards`` only when the field is not None: their
        numbers then count as numbers of the inputs; the user prompt prints them only in the
        card block."""
        check = {k: self.acceptance.get(k) for k in CHECK_KEYS}
        inputs = self.acceptance.get("inputs") or {}
        check["inputs_check"] = inputs.get("inputs_check")
        out = {
            "check": check,
            "origin_counts": dict(self.origin_counts) if self.origin_counts is not None else None,
            "proposer_counts": dict(self.proposer_counts) if self.proposer_counts is not None else None,
            "choices": [
                {k: c.get(k) for k in ("what", "value", "reason", "source")} for c in self.choices
            ]
            if self.choices is not None
            else None,
            "last_report": self.report,
        }
        if self.cards is not None:
            out["cards"] = [dict(card) for card in self.cards]
        return out


def _final_lines(lines: Sequence[Mapping[str, Any]]) -> list[Mapping[str, Any]]:
    """Per (object kind, object name, member) the last write-log line with ``ok`` and
    ``read_back_ok`` true: the values in the case (``handover.json``'s ``values``,
    ``STRUCTURE.md`` 4.8)."""
    last: dict[tuple[str, str, str], Mapping[str, Any]] = {}
    for line in lines:
        if line.get("ok") is True and line.get("read_back_ok") is True:
            key = (str(line.get("object_kind")), str(line.get("object_name")), str(line.get("member")))
            last[key] = line
    return list(last.values())


def origin_counts(lines: Sequence[Mapping[str, Any]]) -> dict[str, int]:
    """The values in the case, counted by origin (``source``), as ``handover.json``'s
    ``origin_counts``."""
    return dict(sorted(Counter(str(x.get("source")) for x in _final_lines(lines)).items()))


def proposer_counts(lines: Sequence[Mapping[str, Any]]) -> dict[str, int]:
    """The values in the case, counted by who proposed them (``by``: ``builder``,
    ``step:<name>``, ``rule`` or ``fallback``, the builder's labelled fallback)."""
    return dict(sorted(Counter(str(x.get("by")) for x in _final_lines(lines)).items()))


def _accept_run(run_folder: Path, run_id: str | None) -> Path:
    accept = run_folder / ACCEPT_DIR
    if run_id is not None:
        if not RUN_ID.match(run_id) or ".." in run_id:
            raise ReviewInputError(f"--run-id {run_id!r}: a run id is one folder name under {ACCEPT_DIR}/, not a path")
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
    proposers = None
    report = None
    if isinstance(build, str) and build:
        loop = run / LOOP_DIR / build
        log = loop / WRITE_LOG
        if _hashed(log, inputs.get("write_log_sha256"), "the write log"):
            lines = _lines(log, WRITE_LOG)
            counts, proposers = origin_counts(lines), proposer_counts(lines)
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
    return ReviewInputs(out_dir.name, out_dir, acceptance, counts, choices, report, record, proposers)


# -- the handbook cards (briefs/HANDBOOK_RAG_2026-12-04.md, section 5, step 3) ---------------


def case_unit_types(run_folder: Path, acceptance: Mapping[str, Any]) -> tuple[tuple[str, ...], dict[str, Any]]:
    """Only when the reviewer's cards are on: the HYSYS types of the case's operations, in the
    record's order, from the ``structure_operations`` of the D0 record under ``d0/`` that hashes
    to ``acceptance.json``'s ``inputs.d0_record_sha256`` (as A1's ``operations_of`` reads them),
    and that record's run id and SHA-256 (None each when none is read). The unit view holds no
    HYSYS type. A record that is missing, unnamed (a bench check), does not hash or does not
    read (A1's module included) gives no type, so the call shows no card: never a refused input."""
    read: dict[str, Any] = {"d0_run_id": None, "d0_record_sha256": None}
    inputs = acceptance.get("inputs")
    expected = inputs.get("d0_record_sha256") if isinstance(inputs, Mapping) else None
    if not isinstance(expected, str) or not expected:
        return (), read
    try:
        from . import a1_variables  # noqa: PLC0415 - read only when the reviewer's cards are on

        records = sorted((Path(run_folder) / D0_DIR).glob(f"*/{D0_RECORD}"), reverse=True)
        found = next((p for p in records if p.is_file() and _sha256(p) == expected), None)
        if found is None:
            return (), read
        read = {"d0_run_id": found.parent.name, "d0_record_sha256": expected}
        operations = a1_variables.operations_of(json.loads(found.read_text(encoding="utf-8")))
        return tuple(op.type for op in operations.values()), read
    except Exception:  # noqa: BLE001 - a record that does not read gives no card, never a refusal
        return (), read


@dataclass(frozen=True)
class ReviewCall:
    """One call of the reviewer as it goes to ``run_agent``: its inputs (with the cards shown,
    when on), the prompts, the schema, the ids shown (the enum of each remark's ``cards``;
    empty: the call keeps :data:`SCHEMA`) and ``retrievals`` (None while the cards are off)."""

    inputs: ReviewInputs
    system_prompt: str
    user_prompt: str
    schema: dict[str, Any]
    ids: tuple[str, ...] = ()
    retrievals: dict[str, Any] | None = None


def _card_call(
    inputs: ReviewInputs, read: Mapping[str, Any], retrieval: Any, fields: Sequence[str], system: str
) -> ReviewCall:
    on = replace(
        inputs,
        record={**inputs.record, **read, **card_inputs(retrieval)},
        cards=[{k: card[k] for k in fields} for card in retrieval.cards],
    )
    ids = tuple(retrieval.ids)
    return ReviewCall(on, system, user_prompt(on, retrieval.block), answer_schema(ids), ids, dict(retrieval.record))


def card_call(ctx: AgentContext, run_folder: Path, inputs: ReviewInputs) -> ReviewCall:
    """Step 3, only when the reviewer's cards are on (the page, section 5, step 3, and the words
    under its table): the D0 record's types, the queries of K-S1's ``reviewer_queries``, one
    retrieval, the cards shown with K-S1's ``PROMPT_FIELDS`` in ``ReviewInputs.cards``, the card
    lines after the instructions, the card block after the last status report and the per-call
    schema. Every exception of the card lines' file, of the tool's helpers, of the block or of the
    schema gives the call of a failed retrieval: no card block, no field ``cards``, the card
    lines where their file reads, and a record that names the error's class (the call site's own
    try)."""
    types, read = case_unit_types(Path(run_folder), inputs.acceptance)
    queries: list[Any] = []
    retrieval = None
    try:
        system = system_prompt(cards=True)  # a build may hold the card lines' file out (section 6, item 6)
        from . import handbook  # noqa: PLC0415 - K-S1's tool, imported only when the reviewer is on

        queries = list(handbook.reviewer_queries(types))
        retrieval = retrieve_cards(ctx, AGENT, queries)
        return _card_call(inputs, read, retrieval, handbook.PROMPT_FIELDS, system)
    except Exception as error:  # noqa: BLE001 - a retrieval never fails a run
        system = with_card_lines_where_read(INSTRUCTIONS.read_text(encoding="utf-8"), CARD_INSTRUCTIONS)
        # the failed record keeps a returned retrieval's seqs (the readers' e_a1cards-3)
        return _card_call(inputs, read, failed_retrieval(error, len(queries), retrieval), (), system)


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
    ids = [
        str(b.get("id"))
        for key in ("blocking", "benchmark")
        for b in inputs.acceptance.get(key) or []
        if isinstance(b, Mapping) and b.get("id") is not None
    ]
    return [*ids, *VERDICT_IDS]


def _object_names(value: Any) -> Iterator[str]:
    """The names of the objects in a structure: each key whose value is an object (the
    record of that object, or a group of them), and each text in a list (a list of
    names). A field's name or a text value (a status, a detail) is no object."""
    if isinstance(value, Mapping):
        for key, sub in value.items():
            if isinstance(sub, Mapping):
                yield str(key)
            yield from _object_names(sub)
    elif isinstance(value, list):
        for item in value:
            if isinstance(item, str):
                yield item
            else:
                yield from _object_names(item)


def known_names(inputs: ReviewInputs) -> set[str]:
    """What ``about`` may name: a check id; a choice's ``what``, or its value when that
    is a name (a package, a member, a stream); an object of the checker's reads or of
    the last status report."""
    names = set(check_ids(inputs))
    for choice in inputs.choices or []:
        if choice.get("what") is not None:
            names.add(str(choice.get("what")))
        if isinstance(choice.get("value"), str):
            names.add(choice["value"])
    for key in ("blocking", "benchmark"):
        for line in inputs.acceptance.get(key) or []:
            if isinstance(line, Mapping):
                names |= set(_object_names(line.get("read")))
                names |= set(_object_names(line.get("value")))
    names |= set(_object_names(inputs.report))
    return {n for n in names if 0 < len(n) <= MAX_NAME}


def known_numbers(inputs: ReviewInputs) -> list[float]:
    """Every number of the inputs: the numbers of the JSON, the numbers written in its
    texts, and the number of entries of each list and each group (so that a count such as
    the number of blocking lines may be written in digits)."""
    out: list[float] = []
    for item in _walk(inputs.shown()):
        if isinstance(item, (list, Mapping)):
            out.append(float(len(item)))
            continue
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


def known_number_words(inputs: ReviewInputs) -> set[str]:
    """The numbers written in words in the inputs' own texts (a reason, a detail): a
    remark may repeat them; every other number in words is refused."""
    return {
        m.group(1).lower()
        for item in _walk(inputs.shown())
        if isinstance(item, str)
        for m in NUMBER_WORDS.finditer(item)
    }


def failed_blocking(inputs: ReviewInputs) -> set[str]:
    """The ids of the blocking lines that the checker marks as failed (``passed`` false):
    a remark about one of them is a ``concern``, never a ``note``, so that the counts of
    line M7 do not show a failed blocking line as a mere observation."""
    return {
        str(line.get("id"))
        for line in inputs.acceptance.get("blocking") or []
        if isinstance(line, Mapping) and line.get("id") and line.get("passed") is False
    }


def check_answer(
    answer: Mapping[str, Any], inputs: ReviewInputs, ids: Sequence[str] = ()
) -> tuple[list[dict[str, Any]] | None, list[str]]:
    """The remarks, checked in code, or the problems. Where cards are shown (``ids``), each
    remark keeps the ids of the cards shown that it names (``cards``); their numbers count as
    numbers of the inputs through ``inputs.shown()``; nothing is refused because of cards."""
    names = known_names(inputs)
    numbers = known_numbers(inputs)
    words = known_number_words(inputs)
    failed = failed_blocking(inputs)
    shown_ids = tuple(ids)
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
        elif kind == "note" and about in failed:
            problems.append(f"{where}: {about} is a blocking line that failed; a remark about it is a concern, not a note")
        if not text:
            problems.append(f"{where}: the text is empty")
        elif len(text) > MAX_TEXT:
            problems.append(f"{where}: the text is longer than {MAX_TEXT} characters")
        for written in numbers_in(text):
            if not any(matches(written, value) for value in numbers):
                problems.append(f"{where}: the number {written} is not a number of the inputs")
        for word in sorted({m.group(1).lower() for m in NUMBER_WORDS.finditer(text)} - words):
            problems.append(
                f"{where}: write the number {word!r} in digits; every number must be a number of the inputs"
            )
        if (about, text) in seen:
            problems.append(f"{where}: the same remark twice")
        seen.add((about, text))
        out.append({"about": about, "kind": kind, "text": text})
        if shown_ids:  # step 3: kept, never checked
            out[-1]["cards"] = named_cards(item.get("cards"), shown_ids)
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


def answer_schema(ids: Sequence[str] = ()) -> dict[str, Any]:
    """:data:`SCHEMA`, or, where cards are shown (``ids``), a per-call copy whose remarks carry the
    required field ``cards`` (an enum of the ids shown). The constant stays for an off call."""
    field = cards_field(ids)
    if field is None:
        return SCHEMA
    schema = copy.deepcopy(SCHEMA)
    item = schema["properties"]["remarks"]["items"]
    item["properties"]["cards"] = field
    item["required"] = [*item["required"], "cards"]
    return schema


def system_prompt(cards: bool = False) -> str:
    text = INSTRUCTIONS.read_text(encoding="utf-8")
    return with_card_lines(text, CARD_INSTRUCTIONS) if cards else text


def user_prompt(inputs: ReviewInputs, block: str = "") -> str:
    """The user prompt; ``block`` is the card block (step 3), the one place where the cards are
    printed (never ``shown()["cards"]``)."""
    shown = inputs.shown()
    lines = [
        "The checker's result (acceptance.json, without its hashes, paths and times):",
        json.dumps(shown["check"], ensure_ascii=False, indent=1),
        "",
        "Values written into the case, by origin (the last accepted write of each value):",
        json.dumps(shown["origin_counts"], ensure_ascii=False)
        if shown["origin_counts"] is not None
        else "none: this check had no write log (a bench check)",
        "The same values, by who proposed them:",
        json.dumps(shown["proposer_counts"], ensure_ascii=False)
        if shown["proposer_counts"] is not None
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
    ]
    if block:  # step 3: after the last status report
        lines += ["", block]
    lines += [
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
    """``review.json``, with the fields of ``STRUCTURE.md`` 4.7."""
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
    # an error here is this code's: exit 8
    budget = REVIEW_BUDGET_S
    if cards_on(ctx, AGENT):  # step 3: the switch's name and the harness's are both "reviewer"
        start = wall_clock()
        call = card_call(ctx, Path(run_folder), inputs)
        budget -= wall_clock() - start  # the retrieval's time comes out of the call's budget
    else:
        call = ReviewCall(inputs, system_prompt(), user_prompt(inputs), SCHEMA)
    inputs = call.inputs
    try:
        outcome = run_agent(
            agent=AGENT,
            ctx=ctx,
            system_prompt=call.system_prompt,
            user_prompt=call.user_prompt,
            schema=call.schema,
            schema_name=SCHEMA_NAME,
            validate=lambda parsed: check_answer(parsed, inputs, call.ids),
            fallback=lambda reason: [],  # the labelled fallback: no remarks
            budget_s=budget,
            retrievals=call.retrievals,  # only when the reviewer is on
        )
    except LiveCallRefused:
        raise
    except Exception as error:  # the harness refused the call (a pin, a schema): no remarks
        call_id = record_agent_error(ctx, AGENT, error, [], retrievals=call.retrievals)
        outcome = AgentOutcome(AGENT, call_id, [], "fallback", AGENT_ERROR, 0, ())
    review = review_record(inputs, outcome)
    path = inputs.out_dir / REVIEW_FILE
    write_json_atomic(path, review)
    return ReviewResult(EXIT["ok"], path, review, outcome)


def main(
    argv: Sequence[str] | None = None,
    *,
    call: Callable[..., Any] | None = None,
    handbook: Callable[..., Any] | None = None,
) -> int:
    """The reviewer's command. ``call`` (a fake model) and ``handbook`` (a stand-in retrieval)
    are for tests only."""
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
    parser.add_argument(
        "--cards",
        type=lambda text: card_switch(text, (AGENT,)),
        default=frozenset(),
        metavar="AGENTS",
        help=(
            "the agents whose handbook cards are on, comma-separated; this command takes only"
            f" '{AGENT}' (briefs/HANDBOOK_RAG_2026-12-04.md, section 4); left out: none"
        ),
    )
    args = parser.parse_args(argv)
    if args.cards and AGENT not in WIRED_CARD_AGENTS:  # refused, never ignored (amendment 126)
        print(
            f"reviewer: refused input: --cards {AGENT}: the reviewer's handbook cards are not wired in this"
            " build (_harness.WIRED_CARD_AGENTS; step 3 of briefs/HANDBOOK_RAG_2026-12-04.md)",
            file=sys.stderr,
        )
        return EXIT["refused"]
    ctx = AgentContext(
        log_dir=args.run_folder / "agents", live=args.live_llm, call=call, cards=args.cards, handbook=handbook
    )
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
