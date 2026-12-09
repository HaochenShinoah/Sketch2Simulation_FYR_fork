from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import traceback
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from sketch2sim.optim import completion
from sketch2sim.optim.completion import CLOSED_LIST, CompletionError, IRGraph
from sketch2sim.optim.completion_exec import (
    COLLECTION_PORTS,
    ENERGY_PORT_TYPES,
    FEED_COLLECTION_TYPES,
)
from sketch2sim.optim.completion_run import load_json, read_block, topology_energy
from sketch2sim.optim.design_basis import Reaction
from sketch2sim.optim.run_folder import new_run_id, write_json_atomic

from ._harness import (
    WIRED_CARD_AGENTS,
    AgentContext,
    AgentOutcome,
    card_ids,
    card_inputs,
    card_switch,
    cards_field,
    cards_on,
    failed_retrieval,
    named_cards,
    retrieve_cards,
    run_agent,
    wall_clock,
    with_card_lines,
    with_card_lines_where_read,
)

AGENT = "basis"
BLOCK_FORMAT = "s2s-basis-block-1"
QUESTIONS_FORMAT = "b-s2-basis-questions-1"
STAGE_DIR = "basis"
BLOCK_FILE = "basis_block.json"
QUESTIONS_FILE = "questions.json"
SCHEMA_NAME = "basis_answer"
INSTRUCTIONS = Path(__file__).with_name("instructions") / "basis.md"
CARD_INSTRUCTIONS = Path(__file__).with_name("instructions") / "basis_cards.md"

EXIT = {"ok": 0, "refused": 2, "named_stop": 6, "error": 8}

STOP_COLUMN_COUNT = "column_count"
STOP_UNIT_TYPE = "unit_type"
STOP_AGENT = "agent_fallback"
STOP_STAGE_RANGE = "stage_range"
STOP_REACTOR_FORM = "reactor_form"
STOP_NO_TEAR = "cycle_without_tear"

BASIS_BUDGET_S = 1500.0

UNIT_VIEW = Path("fork/logs/step7_unit_view.json")
TOPOLOGY = Path("fork/logs/step9_topology.json")
FORK_INPUT = Path("fork/fork_input.json")
BUILD_SCRIPT = Path("fork/outputs/hysys_combined_latest.py")

ANSWERS_FORMAT = "s2s-answers-1"
REACTIONS_FORMAT = "s2s-reactions-1"
NOT_GIVEN = "not given"

STAGE_BASES = ("theoretical", "trays")
SHEET_BASIS = "trays"
COUNTED = {"trays": "the tray section's count", "theoretical": "theoretical stages"}

MIN_TRAYS = 2

RECYCLE_NAME = "RCY-{n}"

STREAM_ROLES = ("feed", "cold_shot", "product")

PLUG_FLOW_TYPE = "pfreactorop"

SUBSTITUTED_FROM = frozenset(m.from_type for m in CLOSED_LIST.values() if m.build)

BED_FROM_TYPES = frozenset(
    m.from_type for m in CLOSED_LIST.values() if m.build and PLUG_FLOW_TYPE in m.to_types
)

QUESTION_PACKAGE = "basis.package"
QUESTION_STAGES = "basis.column.{unit}.stages"
QUESTION_FEED_STAGE = "basis.column.{unit}.feed_stage"
QUESTION_SUBSTITUTION = "basis.substitution.{unit}"
QUESTION_TEARS = "basis.tears"
QUESTION_CYCLE_TEAR = "basis.tears.cycle_{n}"
QUESTION_COLUMN_COUNT = "basis.column_count"
QUESTION_UNIT_TYPE = "basis.unit_type"
QUESTION_REACTOR_FORM = "basis.reactor_form.{unit}"

STAGE_HINT_INPUTS = ("alpha", "x_distillate", "x_bottoms", "x_feed")

DROPPED_KEYS = frozenset({"provenance", "citation", "note"})
META_KEYS = frozenset({"case", "version", "status", "source_sheet_sha256"})
CITATION_TEXT = "[citation removed]"
_CITATION = re.compile(
    r"(?i:\blit:|\bpdf\s+p(?:age)?s?\.?\s*\d|\bpp?\.\s*\d|\bpages?\s+\d|\bet\s+al\b|\bisbn\b"
    r"|\b\d+(?:st|nd|rd|th)\s+ed(?:ition|\.)|\bch(?:apter|ap\.|\.)\s*\d|\btable\s+\d"
    r"|\bfig(?:ure|s?\.)\s*\d|\(\s*(?:1[89]|20)\d\d[a-z]?\s*\))"
    r"|\b[A-Z][a-z]+(?:\s+(?:et\s+al\.?|and|&)(?:\s+[A-Z][a-z]+)?)?,?\s+(?:1[89]|20)\d\d[a-z]?\b"
)


class BasisInputError(ValueError):
    pass


class SheetStop(Exception):
    def __init__(self, name: str, message: str, questions: Sequence[Mapping[str, Any]]):
        super().__init__(message)
        self.name = name
        self.message = message
        self.questions = [dict(q) for q in questions]


class SeamMissing(RuntimeError):
    pass


@dataclass(frozen=True)
class FoldStop:
    name: str
    message: str
    questions: tuple[Mapping[str, Any], ...] = ()


@dataclass(frozen=True)
class D0Stop:
    name: str
    message: str
    questions: tuple[Mapping[str, Any], ...] = ()


@dataclass(frozen=True)
class Folded:
    unit_view: Mapping[str, Any]
    topology: Mapping[str, Any]
    build: Any
    folded: tuple[str, ...] = ()
    stops: tuple[FoldStop, ...] = ()
    rule: Mapping[str, Any] | None = None


DETECTION_RULE = {"id": "detection_only", "version": None}


@dataclass(frozen=True)
class Seam:
    package_list: tuple[str, ...]
    resolve_package: Callable[[str], str]
    read_fork_build: Callable[[Path], Any]
    condenser_type: Callable[[Any, str, Mapping[str, Any]], str]
    hysys_stages: Callable[[int, int, bool], tuple[int, int]]
    stage_range: tuple[int, int]
    unit_types: frozenset[str]
    default_stages: Callable[..., Any] | None = None
    fold: Callable[[Mapping[str, Any], Mapping[str, Any], Any, Mapping[str, Any] | None], Folded] | None = None
    column_feeds: Callable[[Any], D0Stop | None] | None = None
    origin: str = "stand-in"


STAGE_ROWS = ("COLUMN-STAGES-MIN", "COLUMN-STAGES-MAX")


def load_seam() -> Seam:
    try:
        from sketch2sim.optim import case_basis
        from sketch2sim.optim.spec_loop import d0_driver, templates
        from sketch2sim.optim.spec_loop.answers import AnswerSheet
    except ImportError as error:
        raise SeamMissing(
            "stage basis needs B-S1's spec_loop (d0_driver, templates, answers) and C-CB's "
            f"case_basis, which this checkout does not hold ({error}); they meet on "
            "sprint/int-gen-1"
        ) from error
    rows = templates.load_defaults()
    missing = [r for r in STAGE_ROWS if r not in rows or rows[r].value is None]
    if missing:
        raise SeamMissing(f"spec_loop/defaults.csv has no value in the rows {missing}")
    low, high = (int(rows[r].value) for r in STAGE_ROWS)

    def condenser_type(build: Any, column: str, answers: Mapping[str, Any]) -> str:
        sheet = AnswerSheet(path=Path("answers.json"), sha256="", data=answers)
        return str(d0_driver.condenser_type(build, column, sheet))

    return Seam(
        package_list=tuple(dict.fromkeys(d0_driver.PACKAGE_ALIASES.values())),
        resolve_package=d0_driver.resolve_package,
        read_fork_build=d0_driver.read_fork_build,
        condenser_type=condenser_type,
        hysys_stages=d0_driver.hysys_stages,
        stage_range=(low, high),
        unit_types=frozenset(t for t in templates.TEMPLATES if t != "feed"),
        default_stages=case_basis.default_stages,
        fold=fold_from_spec_loop(
            d0_driver, lambda answers: AnswerSheet(path=Path("answers.json"), sha256="", data=answers)
        ),
        column_feeds=column_feeds_from_d0(d0_driver),
        origin="spec_loop.d0_driver, spec_loop/defaults.csv, case_basis",
    )


FOLD_MODULE = "sketch2sim.optim.spec_loop.reflux_fold"
FOLD_FUNCTION = "fold_returns"
STOP_DRAWN_RETURN = "drawn_reflux_return"


def fold_from_spec_loop(
    d0_driver: Any, answer_sheet: Callable[[Mapping[str, Any]], Any] | None = None
) -> Callable[[Mapping[str, Any], Mapping[str, Any], Any, Mapping[str, Any] | None], Folded] | None:
    import importlib

    try:
        module = importlib.import_module(FOLD_MODULE)
    except ImportError:
        module = None
    function = getattr(module, FOLD_FUNCTION, None) if module is not None else None
    if function is not None:

        def fold(unit_view, topology, build, answers=None):
            sheet = answer_sheet(answers) if answer_sheet is not None and answers is not None else None
            return folded_from(function(unit_view, topology, build, sheet=sheet), rule=getattr(module, "RULE", None))

        return fold
    detect = getattr(d0_driver, "reflux_returns", None)
    if detect is None:
        return None
    return lambda unit_view, topology, build, answers=None: detection_only(detect(build), unit_view, topology, build)


def _field(value: Any, key: str, default: Any = None) -> Any:
    if isinstance(value, Mapping):
        return value.get(key, default)
    return getattr(value, key, default)


def folded_from(result: Any, rule: Mapping[str, Any] | None = None) -> Folded:
    stops = tuple(
        FoldStop(
            name=str(_field(entry, "code")),
            message=(
                f"{_field(entry, 'code')} ({_field(entry, 'reason')}): stream"
                f" {_field(entry, 'returned')} into column {_field(entry, 'column')}; the fold"
                " reports it and does not fold it, so stage d0 would stop by the same name"
            ),
            questions=(dict(_field(entry, "question")),) if _field(entry, "question") else (),
        )
        for entry in _field(result, "not_folded") or ()
    )
    folded = tuple(str(_field(fold, "returned")) for fold in _field(result, "folds") or ())
    return Folded(
        unit_view=_field(result, "unit_view"),
        topology=_field(result, "topology"),
        build=_field(result, "build"),
        folded=folded,
        stops=stops,
        rule=dict(rule) if isinstance(rule, Mapping) else None,
    )


def detection_only(found: Sequence[Any], unit_view: Mapping[str, Any], topology: Mapping[str, Any], build: Any) -> Folded:
    stops = []
    for item in found:
        column, returned = str(_field(item, "column")), str(_field(item, "returned"))
        stops.append(
            FoldStop(
                name=STOP_DRAWN_RETURN,
                message=(
                    f"the fork record holds a drawn reflux return: stream {returned} into column"
                    f" {column}, made by tee {_field(item, 'tee')}; no fold of it is in this"
                    " checkout, so stage d0 would stop by the same name"
                ),
                questions=(
                    {
                        "id": f"basis.{STOP_DRAWN_RETURN}.{column}.{returned}",
                        "about": [column, returned],
                        "quantity": None,
                        "asked": "a build of the chain that folds the drawn return into its column",
                        "candidates": None,
                    },
                ),
            )
        )
    return Folded(unit_view=unit_view, topology=topology, build=build, stops=tuple(stops), rule=DETECTION_RULE)


COLUMN_FEEDS_FUNCTION = "check_column_feeds"


def column_feeds_from_d0(d0_driver: Any) -> Callable[[Any], D0Stop | None] | None:
    check = getattr(d0_driver, COLUMN_FEEDS_FUNCTION, None)
    named = getattr(d0_driver, "D0DriverStop", None)
    if check is None or named is None:
        return None

    def column_feeds(build: Any) -> D0Stop | None:
        try:
            check(build)
        except named as stop:
            return D0Stop(
                name=str(stop.code),
                message=str(stop),
                questions=tuple(dict(q) for q in getattr(stop, "questions", ())),
            )
        return None

    return column_feeds


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _short(error: BaseException, limit: int = 300) -> str:
    text = str(error).strip() or type(error).__name__
    return text if len(text) <= limit else text[: limit - 3] + "..."


def _norm(label: str) -> str:
    return re.sub(r"[^0-9a-z]+", "", str(label).casefold())


def sheet_for_prompt(value: Any) -> tuple[Any, list[str]]:
    removed: list[str] = []

    def walk(item: Any, path: str) -> Any:
        if isinstance(item, Mapping):
            out = {}
            case_place = item.get("kind") == "case"
            for key, sub in item.items():
                if (
                    str(key) in DROPPED_KEYS
                    or (path == "$" and str(key) in META_KEYS)
                    or (case_place and key == "label")
                ):
                    removed.append(f"{path}.{key}")
                    continue
                out[key] = walk(sub, f"{path}.{key}")
            return out
        if isinstance(item, list):
            return [walk(sub, f"{path}[{i}]") for i, sub in enumerate(item)]
        if isinstance(item, str) and _CITATION.search(item):
            removed.append(path)
            return CITATION_TEXT
        return item

    return walk(value, "$"), removed


@dataclass(frozen=True)
class Sheet:
    answers: Mapping[str, Any]
    reactions: Mapping[str, Any] | None
    answers_sha256: str
    reactions_sha256: str | None


def _load_sheet_file(path: Path, what: str) -> Any:
    path = Path(path)
    if not path.is_file():
        raise BasisInputError(f"{what}: no file {path}")
    try:
        return load_json(path)
    except CompletionError as error:
        raise BasisInputError(f"{what}: {_short(error)}") from error


def load_sheet(answers_path: Path, reactions_path: Path | None = None) -> Sheet:
    answers = _load_sheet_file(answers_path, "answers.json")
    if not isinstance(answers, Mapping) or answers.get("format") != ANSWERS_FORMAT:
        raise BasisInputError(f"answers.json: not an answer sheet of format {ANSWERS_FORMAT!r}")
    components = answers.get("components")
    if not isinstance(components, list) or not components:
        raise BasisInputError("answers.json: 'components' must be a non-empty list")
    for i, entry in enumerate(components):
        if not isinstance(entry, Mapping) or not _text_value(entry):
            raise BasisInputError(f"answers.json: components[{i}] has no name as its value")
    for key in ("columns", "values", "answers_to_questions"):
        if not isinstance(answers.get(key, []), list):
            raise BasisInputError(f"answers.json: {key!r} must be a list")
    reactions = None
    reactions_sha = None
    if reactions_path is not None:
        reactions = _load_sheet_file(reactions_path, "reactions.json")
        if not isinstance(reactions, Mapping) or reactions.get("format") != REACTIONS_FORMAT:
            raise BasisInputError(
                f"reactions.json: not a reactions file of format {REACTIONS_FORMAT!r}"
            )
        listed = reactions.get("reactions")
        if not isinstance(listed, list) or not listed:
            raise BasisInputError("reactions.json: 'reactions' must be a non-empty list")
        for i, item in enumerate(listed):
            try:
                Reaction.model_validate(item)
            except ValueError as error:
                raise BasisInputError(f"reactions.json: reactions[{i}]: {_short(error)}") from error
        reactions_sha = _sha256_file(reactions_path)
    return Sheet(answers, reactions, _sha256_file(answers_path), reactions_sha)


def _text_value(entry: Any) -> str | None:
    if isinstance(entry, Mapping) and isinstance(entry.get("value"), str):
        text = entry["value"].strip()
        return text or None
    return None


def _count_value(entry: Any) -> int | None:
    if isinstance(entry, Mapping):
        value = entry.get("value")
        if isinstance(value, int) and not isinstance(value, bool):
            return value
    return None


def _unique_names(names: Sequence[str]) -> list[str]:
    seen: set[str] = set()
    out = []
    for name in names:
        key = completion.component_key(name)
        if key and key not in seen:
            seen.add(key)
            out.append(name)
    return out


def sheet_species(sheet: Sheet) -> list[str]:
    names = [_text_value(e) or "" for e in sheet.answers.get("components") or []]
    product = sheet.answers.get("product")
    if isinstance(product, Mapping) and isinstance(product.get("component"), str):
        names.append(product["component"])
    for entry in sheet.answers.get("values") or []:
        if (
            isinstance(entry, Mapping)
            and entry.get("quantity") == "composition"
            and isinstance(entry.get("value"), Mapping)
        ):
            names.extend(str(k) for k in entry["value"])
    for reaction in (sheet.reactions or {}).get("reactions") or []:
        names.extend(str(k) for k in reaction.get("stoichiometry") or {})
        if isinstance(reaction.get("base_component"), str):
            names.append(reaction["base_component"])
        kinetics = reaction.get("kinetics")
        if isinstance(kinetics, Mapping) and isinstance(kinetics.get("orders"), Mapping):
            names.extend(str(k) for k in kinetics["orders"])
    return _unique_names([n.strip() for n in names if n and n.strip()])


@dataclass(frozen=True)
class ForkRecord:
    graph: IRGraph
    types: Mapping[str, str]
    built_names: Mapping[str, str]
    cycles: tuple[tuple[str, ...], ...]
    build: Any
    hashes: Mapping[str, str | None]
    folded: tuple[str, ...] = ()
    fold_stops: tuple[FoldStop, ...] = ()
    fold_ran: bool = False
    fold_rule: Mapping[str, Any] | None = None

    def inlets(self, unit: str) -> list[str]:
        return [s.id for s in self.graph.streams.values() if s.to_unit == unit]

    def outlets(self, unit: str) -> list[str]:
        return [s.id for s in self.graph.streams.values() if s.from_unit == unit]

    @property
    def columns(self) -> list[str]:
        return [u for u in self.graph.units if self.types[u] in completion.COLUMN_TYPES]

    def taken_names(self) -> set[str]:
        names = {*self.graph.units, *self.graph.units.values(), *self.built_names.values()}
        names |= {s.id for s in self.graph.streams.values()}
        names |= {s.name for s in self.graph.streams.values()}
        return {str(n).casefold() for n in names}


def load_fork_record(run_folder: Path, seam: Seam, answers: Mapping[str, Any] | None = None) -> ForkRecord:
    folder = Path(run_folder)
    paths = {"unit_view": folder / UNIT_VIEW, "topology": folder / TOPOLOGY}
    for what, path in paths.items():
        if not path.is_file():
            raise BasisInputError(f"the fork record has no {path} ({what})")
    try:
        unit_view = load_json(paths["unit_view"])
        topology = load_json(paths["topology"])
    except CompletionError as error:
        raise BasisInputError(f"the fork record: {_short(error)}") from error
    script = folder / BUILD_SCRIPT
    if not script.is_file():
        raise BasisInputError(f"the fork record has no build script {script}")
    try:
        build = seam.read_fork_build(script)
    except Exception as error:
        raise BasisInputError(f"the build script cannot be read: {_short(error)}") from error
    folded_streams: tuple[str, ...] = ()
    fold_stops: tuple[FoldStop, ...] = ()
    fold_ran, fold_rule = False, None
    if seam.fold is not None:
        try:
            folded = seam.fold(unit_view, topology, build, answers)
        except Exception as error:
            raise BasisInputError(f"the fold of the fork record: {_short(error)}") from error
        fold_ran, fold_rule = True, getattr(folded, "rule", None)
        fold_stops = tuple(folded.stops)
        if not fold_stops:
            unit_view, topology, build = folded.unit_view, folded.topology, folded.build
            folded_streams = tuple(folded.folded)
    try:
        graph = completion.ir_graph(unit_view)
        topology_energy(topology)
        cycles = tuple(completion.simple_cycles(graph))
    except CompletionError as error:
        raise BasisInputError(f"the fork record: {_short(error)}") from error
    built_units = getattr(build, "units", None) or {}
    missing = [u for u in graph.units if u not in built_units]
    if missing:
        raise BasisInputError(f"the build script holds no unit {missing} of the unit view")
    types = {u: str(built_units[u].type) for u in graph.units}
    built_names = {
        str(u): str(record.get("name"))
        for u, record in (topology.get("units") or {}).items()
        if isinstance(record, Mapping)
    }
    fork_input = folder / FORK_INPUT
    hashes = {
        "unit_view": _sha256_file(paths["unit_view"]),
        "topology": _sha256_file(paths["topology"]),
        "fork_input": _sha256_file(fork_input) if fork_input.is_file() else None,
        "build_script": _sha256_file(script),
    }
    return ForkRecord(
        graph,
        types,
        built_names,
        cycles,
        build,
        hashes,
        folded=folded_streams,
        fold_stops=fold_stops,
        fold_ran=fold_ran,
        fold_rule=fold_rule,
    )


def fold_entry(record: ForkRecord) -> dict[str, Any]:
    if not record.fold_ran:
        result = "not run"
    elif record.fold_stops:
        result = "stopped"
    elif record.folded:
        result = "folded"
    else:
        result = "no return found"
    return {
        "ran": record.fold_ran,
        "rule": dict(record.fold_rule) if record.fold_rule is not None else None,
        "returned": list(record.folded),
        "stops": [stop.name for stop in record.fold_stops],
        "result": result,
    }


def _choice(what: str, value: Any, reason: str, source: str) -> dict[str, Any]:
    return {"what": what, "value": value, "reason": reason, "source": source, "call_id": None}


def _answered_questions(answers: Mapping[str, Any]) -> dict[str, Mapping[str, Any]]:
    out: dict[str, Mapping[str, Any]] = {}
    for item in answers.get("answers_to_questions") or []:
        if not isinstance(item, Mapping):
            continue
        question, answer = item.get("id"), item.get("answer")
        if isinstance(question, str) and isinstance(answer, Mapping):
            if answer.get("value") is not None:
                out[question] = answer
    return out


def sheet_column(answers: Mapping[str, Any], record: ForkRecord, column: str) -> Mapping[str, Any] | None:
    entries = [c for c in answers.get("columns") or [] if isinstance(c, Mapping)]
    keys = {_norm(column), _norm(record.graph.units.get(column, "")), _norm(record.built_names.get(column, ""))}
    keys.discard("")
    hits = [c for c in entries if _norm(str(c.get("label", ""))) in keys]
    if len(hits) > 1:
        raise BasisInputError(f"answers.json names the column {column!r} {len(hits)} times")
    if hits:
        return hits[0]
    return entries[0] if len(entries) == 1 else None


@dataclass(frozen=True)
class Copied:
    package: dict[str, Any] | None
    stages: dict[str, Any] | None
    feed_stage: dict[str, Any] | None
    basis: str = SHEET_BASIS


def _outside(value: Any, low: int, high: int) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 1 and not low <= value <= high


def tray_section(seam: Seam, stages: int, basis: str, partial: bool) -> int:
    if basis == "theoretical":
        return int(seam.hysys_stages(stages, 1, partial)[0])
    return int(stages)


def _too_few_trays(value: Any, basis: Any, seam: Seam, partial: bool) -> bool:
    return (
        isinstance(value, int)
        and not isinstance(value, bool)
        and value >= 1
        and basis in STAGE_BASES
        and tray_section(seam, value, basis, partial) < MIN_TRAYS
    )


def copy_from_sheet(sheet: Sheet, record: ForkRecord, column: str, seam: Seam, partial: bool) -> Copied:
    answers = sheet.answers
    asked = _answered_questions(answers)
    high = seam.stage_range[1]

    def given(entry: Any, question: str) -> tuple[Any, str, str, Mapping[str, Any]] | None:
        if isinstance(entry, Mapping) and entry.get("value") is not None:
            return (
                entry["value"],
                "answer",
                f"given by the sheet (answers.json, entry {entry.get('id', '?')})",
                entry,
            )
        if question in asked:
            entry = asked[question]
            return (
                entry["value"],
                "user_added",
                f"added by the user after a stop (answers_to_questions, {question})",
                entry,
            )
        return None

    package = None
    found = given(answers.get("property_package"), QUESTION_PACKAGE)
    if found is not None:
        value, source, reason, _ = found
        try:
            name = seam.resolve_package(str(value))
        except Exception as error:
            raise BasisInputError(
                f"answers.json: the package {value!r} is not in the package list "
                f"{list(seam.package_list)} ({_short(error)})"
            ) from error
        package = _choice("package", name, reason, source)

    entry = sheet_column(answers, record, column) or {}
    counts: dict[str, dict[str, Any] | None] = {}
    bases: dict[str, str] = {}
    for key, template in (("stages", QUESTION_STAGES), ("feed_stage", QUESTION_FEED_STAGE)):
        question = template.format(unit=column)
        found = given(entry.get(key), question)
        if found is None:
            counts[key] = None
            continue
        value, source, reason, stated = found
        if (
            key == "stages"
            and source == "answer"
            and question in asked
            and _too_few_trays(value, stated.get("stage_basis", SHEET_BASIS), seam, partial)
        ):
            stated = asked[question]
            value, source = stated["value"], "user_added"
            reason = (
                f"added by the user after the stop {STOP_STAGE_RANGE} (answers_to_questions,"
                f" {question}), in place of the sheet's count, whose tray section holds fewer"
                f" than {MIN_TRAYS} trays"
            )
        if isinstance(value, bool) or not isinstance(value, int) or value < 1:
            raise BasisInputError(f"the sheet's {key} of the column {column!r} is not a whole number from 1: {value!r}")
        basis = stated.get("stage_basis", SHEET_BASIS) if isinstance(stated, Mapping) else SHEET_BASIS
        if basis not in STAGE_BASES:
            raise BasisInputError(
                f"the sheet's {key} of the column {column!r} states the stage_basis {basis!r};"
                f" it must be one of {list(STAGE_BASES)}"
            )
        bases[key] = basis
        counts[key] = _choice(f"column.{column}.{key}", value, reason, source)
    if len(set(bases.values())) > 1:
        raise BasisInputError(
            f"the sheet gives the column {column!r} its stages in {bases['stages']} and its feed"
            f" stage in {bases['feed_stage']}: one basis for both"
        )
    basis = next(iter(bases.values()), SHEET_BASIS)
    stages, feed = counts["stages"], counts["feed_stage"]
    trays = tray_section(seam, stages["value"], basis, partial) if stages is not None else None
    if trays is not None and trays < MIN_TRAYS:
        who = "the sheet's" if stages["source"] == "answer" else "the added answer's"
        raise SheetStop(
            STOP_STAGE_RANGE,
            f"{who} {stages['value']} stages of the column {column!r} ({COUNTED[basis]}) give a"
            f" tray section of {trays} tray{'' if trays == 1 else 's'}; a stage count that the"
            f" user gives must give at least {MIN_TRAYS} trays",
            [
                {
                    "id": QUESTION_STAGES.format(unit=column),
                    "about": column,
                    "quantity": "stage_count",
                    "asked": (
                        f"the column's stage count ({COUNTED[basis]}), giving a tray section of at"
                        f" least {MIN_TRAYS} trays: {who} {stages['value']} gives {trays}"
                    ),
                    "candidates": [],
                }
            ],
        )
    if feed is not None and feed["value"] > (stages["value"] if stages is not None else high):
        raise BasisInputError(
            f"the sheet's feed stage {feed['value']} of the column {column!r} lies above its"
            f" {stages['value'] if stages is not None else high} stages"
        )
    return Copied(package, stages, feed, basis)


@dataclass(frozen=True)
class Asks:
    package: bool
    substitutions: tuple[str, ...]
    tears: bool
    column: str
    stages: bool
    feed_stage: bool
    sheet_basis: str = SHEET_BASIS

    @property
    def column_asked(self) -> bool:
        return self.stages or self.feed_stage

    @property
    def bases(self) -> tuple[str, ...]:
        return STAGE_BASES if self.stages and self.feed_stage else (self.sheet_basis,)


def asks_for(record: ForkRecord, copied: Copied, column: str) -> Asks:
    return Asks(
        package=copied.package is None,
        substitutions=tuple(u for u in record.graph.units if record.types[u] in SUBSTITUTED_FROM),
        tears=bool(record.cycles),
        column=column,
        stages=copied.stages is None,
        feed_stage=copied.feed_stage is None,
        sheet_basis=copied.basis,
    )


def stage_hint(seam: Seam, known: Mapping[str, float]) -> str | None:
    if seam.default_stages is None or any(k not in known for k in STAGE_HINT_INPUTS):
        return None
    estimate = seam.default_stages(**{k: known[k] for k in STAGE_HINT_INPUTS})
    return (
        f"the DEFAULT stage rule gives {estimate.n_stages} theoretical stages with the feed"
        f" on stage {estimate.feed_stage}, from {dict(known)}; a hint, not a rule"
    )


def card_queries(
    asks: Asks, column_type: str | None
) -> tuple[list[tuple[str | None, str | None, str]], dict[str, tuple[int, ...]]]:
    queries: list[tuple[str | None, str | None, str]] = []
    parts: dict[str, list[int]] = {"package": [], "column": []}
    for asked, part, query in (
        (asks.package, "package", ("any", None, "property_package")),
        (asks.stages, "column", ("column", column_type, "stage_count")),
        (asks.feed_stage, "column", ("column", column_type, "feed_stage")),
    ):
        if asked:
            parts[part].append(len(queries))
            queries.append(query)
    return queries, {part: tuple(indexes) for part, indexes in parts.items()}


@dataclass(frozen=True)
class PlanCards:
    retrieval: Any
    package: tuple[str, ...]
    column: tuple[str, ...]


@dataclass(frozen=True)
class Plan:
    record: ForkRecord
    sheet: Sheet
    seam: Seam
    copied: Copied
    asks: Asks
    required: tuple[str, ...]
    partial: bool
    inputs: Mapping[str, str | None]
    cards: PlanCards | None = None


def system_prompt(cards: bool = False) -> str:
    text = INSTRUCTIONS.read_text(encoding="utf-8")
    return with_card_lines(text, CARD_INSTRUCTIONS) if cards else text


def _stream(record: ForkRecord, stream_id: str) -> str:
    s = record.graph.streams[stream_id]
    return f"{s.id} ({s.from_unit or 'feed'} -> {s.to_unit or 'product'})"


def user_prompt(plan: Plan) -> str:
    record, asks, seam = plan.record, plan.asks, plan.seam
    lines = [
        "The flowsheet as the drawing reader built it. Ids are the reader's; labels are"
        " the drawing's.",
        "",
        "Units (id | label | HYSYS type):",
    ]
    lines += [f"- {u} | {label} | {record.types[u]}" for u, label in record.graph.units.items()]
    lines += ["", "Material streams (id | label | from | to); feed and product mark the ends of the flowsheet:"]
    lines += [
        f"- {s.id} | {s.name} | {s.from_unit or 'feed'} | {s.to_unit or 'product'}"
        for s in record.graph.streams.values()
    ]
    if plan.cards is not None and plan.cards.retrieval.block:
        lines += ["", plan.cards.retrieval.block]
    lines += ["", "Cycles of the graph (the streams of each, in order), each with the streams that code ranks first as its tear:"]
    ranking = rank_tears(record, dict.fromkeys(asks.substitutions), record.cycles) if record.cycles else None
    if ranking is not None:
        for i, cycle in enumerate(record.cycles):
            lines.append(f"{i + 1}. " + ", ".join(_stream(record, s) for s in cycle))
            if ranking.ranked:
                lines.append(f"   ranks first: {', '.join(ranking.allowed[i]) or 'none'}")
            else:
                lines.append(
                    "   not ranked (the walk that finds the paths from a fresh feed to a product"
                    f" stopped at its cap); can take a Recycle: {', '.join(ranking.candidates[i]) or 'none'}"
                )
    else:
        lines.append("none")
    lines += ["", "The closed list of substitutions (member: from type -> to types, in order):"]
    lines += [
        f"- {m.id}: {m.from_type} -> {list(m.to_types)}" for m in CLOSED_LIST.values() if m.build
    ]
    lines += ["", f"Property packages: {', '.join(seam.package_list)}"]
    low, high = seam.stage_range
    sheet_count = plan.copied.stages
    if sheet_count is not None and _outside(sheet_count["value"], low, high):
        lines += [
            "",
            f"Number of stages of a column: not asked; the sheet gives {sheet_count['value']}"
            f" ({COUNTED[plan.copied.basis]}), taken as given.",
        ]
    else:
        lines += ["", f"Number of stages of a column: from {low} to {high}."]
    hint = stage_hint(seam, {})
    lines.append(
        f"Stage rule: {hint}."
        if hint
        else "Stage rule: no hint is offered; its inputs (the relative volatility of the key"
        " components and the light key's fractions in feed, distillate and bottoms) are not"
        " known before a solve."
    )
    answers, _ = sheet_for_prompt(plan.sheet.answers)
    lines += [
        "",
        "The user's sheet, with every provenance and book citation removed.",
        "answers.json:",
        json.dumps(answers, indent=1, ensure_ascii=False),
    ]
    if plan.sheet.reactions is not None:
        reactions, _ = sheet_for_prompt(plan.sheet.reactions)
        lines += ["reactions.json:", json.dumps(reactions, indent=1, ensure_ascii=False)]
    else:
        lines.append("reactions.json: none (the sheet has no reactions)")
    lines += ["", "What you answer, and only this:"]
    if asks.package:
        lines.append("- package: the name of one package of the list, with a reason.")
    else:
        lines.append(f"- package: not asked; the sheet gives {plan.copied.package['value']}.")
    if asks.substitutions:
        units = ", ".join(f"{u} ({record.types[u]})" for u in asks.substitutions)
        lines.append(
            f"- substitutions: one entry for each of these units and for no other: {units}."
            " 'cold_shots' lists the ids of a conversion reactor's inlets that are cold shots,"
            " and is empty when none is and for every other unit. 'streams' names the feed,"
            " cold shot and product stream ids for a member of several objects, and is null"
            " for any other member."
        )
    else:
        lines.append("- substitutions: not asked; no unit needs one.")
    if asks.tears:
        rule = (
            "one of the streams that rank first on one of its cycles"
            if ranking is not None and ranking.ranked
            else "a stream of one of its cycles that can take a Recycle"
        )
        lines.append(
            "- tears: the streams that together cut every cycle above, each with a reason; each"
            f" tear must be {rule}."
        )
    else:
        lines.append("- tears: not asked; the graph has no cycle.")
    column = asks.column
    if asks.column_asked:
        parts = [p for p, on in (("stages", asks.stages), ("feed_stage", asks.feed_stage)) if on]
        given = [
            f"{c['what'].rsplit('.', 1)[-1]} = {c['value']} ({COUNTED[plan.copied.basis]})"
            for c in (plan.copied.stages, plan.copied.feed_stage)
            if c is not None
        ]
        text = f"- column {column} ({record.types[column]}): {', '.join(parts)}"
        if asks.stages:
            text += ", stages_basis"
        text += ", with a reason."
        if given:
            text += f" The sheet gives {', '.join(given)}; your stages_basis is then {plan.copied.basis!r}."
        lines.append(text)
    else:
        lines.append(f"- column {column}: not asked; the sheet gives its stages and feed stage.")
    lines.append(
        "- add_species: species to add to the required components, each with a reason;"
        " an empty list when none is needed. Required already: "
        + ", ".join(plan.required)
        + "."
    )
    return "\n".join(lines)


def _object(properties: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "type": "object",
        "properties": dict(properties),
        "required": list(properties),
        "additionalProperties": False,
    }


def answer_schema(plan: Plan) -> dict[str, Any]:
    asks = plan.asks
    stream_ids = list(plan.record.graph.streams)
    text = {"type": "string"}
    shown = plan.cards
    properties: dict[str, Any] = {}
    if asks.package:
        package: dict[str, Any] = {"name": text, "reason": text}
        field = cards_field(shown.package) if shown is not None else None
        if field is not None:
            package["cards"] = field
        properties["package"] = _object(package)
    if asks.substitutions:
        streams = _object({role: {"type": "string", "enum": stream_ids} for role in STREAM_ROLES})
        streams["type"] = ["object", "null"]
        properties["substitutions"] = {
            "type": "array",
            "items": _object(
                {
                    "unit_id": {"type": "string", "enum": list(asks.substitutions)},
                    "from": text,
                    "cold_shots": {"type": "array", "items": {"type": "string", "enum": stream_ids}},
                    "to": {"type": "array", "items": text},
                    "streams": streams,
                    "reason": text,
                }
            ),
        }
    if asks.tears:
        properties["tears"] = {
            "type": "array",
            "items": _object({"stream_id": {"type": "string", "enum": stream_ids}, "reason": text}),
        }
    if asks.column_asked:
        column: dict[str, Any] = {"unit_id": {"type": "string", "enum": [asks.column]}}
        if asks.stages:
            column["stages"] = {"type": "integer"}
            column["stages_basis"] = {"type": "string", "enum": list(asks.bases)}
        if asks.feed_stage:
            column["feed_stage"] = {"type": "integer"}
        column["reason"] = text
        field = cards_field(shown.column) if shown is not None else None
        if field is not None:
            column["cards"] = field
        properties["column"] = _object(column)
    properties["add_species"] = {"type": "array", "items": _object({"name": text, "reason": text})}
    return _object(properties)


def _reason(item: Any, where: str, problems: list[str]) -> str:
    reason = item.get("reason") if isinstance(item, Mapping) else None
    if not isinstance(reason, str) or not reason.strip():
        problems.append(f"{where}: give a reason in words")
        return ""
    return reason.strip()


def _free_name(template: str, taken: set[str]) -> str:
    n = 1
    while template.format(n=n).casefold() in taken:
        n += 1
    name = template.format(n=n)
    taken.add(name.casefold())
    return name


def _object_names(unit: str, member: completion.Member, taken: set[str]) -> list[str]:
    names = []
    for role in member.roles:
        base = f"{unit} {role.replace('_', ' ')}"
        name, n = base, 1
        while name.casefold() in taken:
            n += 1
            name = f"{base} {n}"
        taken.add(name.casefold())
        names.append(name)
    return names


FORM_LIMIT = (
    "the closed list builds a conversion reactor as one adiabatic bed when no inlet is a cold"
    " shot, or as two beds with one cold shot between them when the reactor has exactly two"
    " inlets and one product; no member builds this form"
)


@dataclass(frozen=True)
class ReactorForms:
    message: str
    questions: tuple[dict[str, Any], ...]
    problems: tuple[str, ...] = ()


def reactor_form_question(record: ForkRecord, unit: str, asked: str) -> dict[str, Any]:
    return {
        "id": QUESTION_REACTOR_FORM.format(unit=unit),
        "about": unit,
        "quantity": None,
        "asked": asked,
        "candidates": [m.id for m in CLOSED_LIST.values() if m.build and m.from_type == record.types[unit]],
    }


def cold_shot_misfit(record: ForkRecord, unit: str, cold: Sequence[str]) -> str | None:
    inlets, outlets = record.inlets(unit), record.outlets(unit)
    if len(cold) >= 2:
        return f"the basis agent reads {len(cold)} cold shots {list(cold)} at the reactor {unit!r}"
    if len(cold) == 1 and (len(inlets) != 2 or len(outlets) != 1):
        return (
            f"the basis agent reads the cold shot {cold[0]!r} at the reactor {unit!r}, whose"
            f" inlets are {inlets} and whose outlets are {outlets}"
        )
    return None


def reactor_loops(record: ForkRecord) -> dict[str, list[str]]:
    loops: dict[str, list[str]] = {}
    for unit in record.graph.units:
        if record.types.get(unit) not in BED_FROM_TYPES:
            continue
        for start in record.outlets(unit):
            stream = record.graph.streams[start]
            path, seen = [stream.id], {unit}
            while stream.to_unit is not None and stream.to_unit not in seen:
                ahead = stream.to_unit
                ins, outs = record.inlets(ahead), record.outlets(ahead)
                if len(ins) != 1 or len(outs) != 1:
                    break
                seen.add(ahead)
                stream = record.graph.streams[outs[0]]
                path.append(stream.id)
            if stream.to_unit == unit:
                loops[unit] = path
                break
    return loops


def member_stream_problems(record: ForkRecord, unit: str, streams: Any) -> list[str]:
    if not isinstance(streams, Mapping) or set(streams) != set(STREAM_ROLES):
        return [f"'streams' must name {list(STREAM_ROLES)} by stream id"]
    inlets, outlets = record.inlets(unit), record.outlets(unit)
    feed, cold, product = (str(streams[r]) for r in STREAM_ROLES)
    problems = []
    if feed == cold or sorted((feed, cold)) != sorted(inlets):
        problems.append(
            f"the feed {feed!r} and the cold shot {cold!r} must be the unit's two inlets {inlets}"
        )
    if outlets != [product]:
        problems.append(f"the product {product!r} must be the unit's one outlet; it has {outlets}")
    return problems


def tear_problems(
    record: ForkRecord,
    stream_id: str,
    replaced: Mapping[str, completion.Member | None],
    noun: str = "tear",
) -> list[str]:
    stream = record.graph.streams.get(stream_id)
    if stream is None or stream.to_unit is None:
        return []
    unit = stream.to_unit
    if unit in replaced:
        member = replaced[unit]
        who = f"the member {member.id!r}" if member is not None else "a member of the closed list"
        return [f"the {noun} {stream_id!r} enters {unit!r}, which {who} replaces; a tear must enter a unit that stays"]
    type_ = record.types[unit]
    ports = completion.PORTS.get(type_, {}).get("in", {})
    if ports and all(
        p in COLLECTION_PORTS and (p != "Feeds" or type_ not in FEED_COLLECTION_TYPES)
        for p in ports
    ):
        return [
            f"the {noun} {stream_id!r} enters {unit!r} ({type_}) through {sorted(ports)}: a"
            " Recycle's product goes onto a single inlet, or onto the feeds of a"
            f" {' or '.join(sorted(FEED_COLLECTION_TYPES))}"
        ]
    return []


WALK_CAP = 100_000

TEE_TYPE = "teeop"

TWO_SIDES: Mapping[str, Mapping[str, str]] = {
    "heatexop": {"tube_in": "tube", "tube_out": "tube", "shell_in": "shell", "shell_out": "shell"},
    "dynamicfiredheaterop": {
        "fired_in": "process",
        "fired_out": "process",
        "fuel_in": "fuel",
        "flue_gas_out": "fuel",
    },
}

FEED_RULE = (
    "a tear must be a recycle stream: on each cycle, of the streams that can take a Recycle,"
    " first one that no path from a fresh feed to a product uses without passing a unit twice,"
    " then one that cuts the fewest units off from every fresh feed, then one that cuts the"
    " fewest links between a fresh feed and a unit that it reaches; each side of an exchanger"
    " or a fired heater counts as a unit of its own where the build gives the side of each of"
    " its streams, and a tee that the tear alone feeds counts in neither"
)


@dataclass(frozen=True)
class Sides:
    into: Mapping[str, str | None]
    out_of: Mapping[str, str | None]
    unsided: frozenset[str]
    order: tuple[str, ...]


def sides_of(record: ForkRecord) -> Sides:
    graph = record.graph
    build = getattr(record, "build", None)
    roles: dict[tuple[str, str, bool], str] = {}
    for u, s, r in getattr(build, "connections", None) or ():
        roles[(str(u), str(s), str(r).endswith("_in"))] = str(r)
    split: dict[str, dict[tuple[str, bool], str]] = {}
    unsided: set[str] = set()
    for unit in graph.units:
        table = TWO_SIDES.get(str(record.types.get(unit)))
        if table is None:
            continue
        ins = [s.id for s in graph.streams.values() if s.to_unit == unit]
        outs = [s.id for s in graph.streams.values() if s.from_unit == unit]
        ends = [(s, True) for s in ins] + [(s, False) for s in outs]
        found = {(s, enters): table.get(roles.get((unit, s, enters), "")) for s, enters in ends}
        if all(side is not None for side in found.values()):
            split[unit] = {end: str(side) for end, side in found.items()}
        elif len(ins) > 1 or len(outs) > 1:
            unsided.add(unit)

    def node(unit: str | None, stream: str, enters: bool) -> str | None:
        if unit is None or unit not in split:
            return unit
        return f"{unit} ({split[unit][(stream, enters)]} side)"

    order: list[str] = []
    for unit in graph.units:
        if unit in split:
            used = set(split[unit].values())
            named = dict.fromkeys(TWO_SIDES[record.types[unit]].values())
            order += [f"{unit} ({side} side)" for side in named if side in used]
        else:
            order.append(unit)
    return Sides(
        into={s.id: node(s.to_unit, s.id, True) for s in graph.streams.values()},
        out_of={s.id: node(s.from_unit, s.id, False) for s in graph.streams.values()},
        unsided=frozenset(unsided),
        order=tuple(order),
    )


def _whole_units(graph: IRGraph) -> Sides:
    return Sides(
        into={s.id: s.to_unit for s in graph.streams.values()},
        out_of={s.id: s.from_unit for s in graph.streams.values()},
        unsided=frozenset(),
        order=tuple(graph.units),
    )


@dataclass(frozen=True)
class OnceThrough:
    paths: Mapping[str, tuple[str, ...]]
    complete: bool
    steps: int


def once_through(graph: IRGraph, cap: int | None = None, sides: Sides | None = None) -> OnceThrough:
    cap = WALK_CAP if cap is None else cap
    sides = _whole_units(graph) if sides is None else sides
    outlets: dict[str, list[str]] = {}
    for stream in graph.streams.values():
        source = sides.out_of[stream.id]
        if source is not None:
            outlets.setdefault(source, []).append(stream.id)
    paths: dict[str, tuple[str, ...]] = {}
    steps = 0
    for feed in graph.streams.values():
        if feed.from_unit is not None or feed.to_unit is None:
            continue
        first = str(sides.into[feed.id])
        path, nodes = [feed.id], [first]
        todo = [iter(outlets.get(first, ()))]
        while todo:
            stream_id = next(todo[-1], None)
            if stream_id is None:
                todo.pop()
                nodes.pop()
                path.pop()
                continue
            steps += 1
            if steps > cap:
                return OnceThrough(paths, False, cap)
            target = sides.into[stream_id]
            if target is None:
                found = (*path, stream_id)
                for marked in found:
                    paths.setdefault(marked, found)
            elif target not in nodes:
                path.append(stream_id)
                nodes.append(target)
                todo.append(iter(outlets.get(target, ())))
    return OnceThrough(paths, True, steps)


def fresh_feeds(graph: IRGraph) -> list[str]:
    return [s.id for s in graph.streams.values() if s.from_unit is None and s.to_unit is not None]


def fed_units(
    graph: IRGraph,
    cut: Sequence[str] = (),
    feeds: Sequence[str] | None = None,
    sides: Sides | None = None,
) -> set[str]:
    sides = _whole_units(graph) if sides is None else sides
    taken_out = set(cut)
    downstream: dict[str, list[str]] = {}
    for stream in graph.edges():
        if stream.id not in taken_out:
            downstream.setdefault(str(sides.out_of[stream.id]), []).append(str(sides.into[stream.id]))
    sources = fresh_feeds(graph) if feeds is None else feeds
    reached = {str(sides.into[f]) for f in sources if f not in taken_out}
    todo = list(reached)
    while todo:
        for node in downstream.get(todo.pop(), ()):
            if node not in reached:
                reached.add(node)
                todo.append(node)
    return reached


def idle_tee(record: ForkRecord, stream_id: str) -> str | None:
    graph = record.graph
    unit = graph.streams[stream_id].to_unit
    if unit is None or record.types.get(unit) != TEE_TYPE:
        return None
    return unit if [s.id for s in graph.streams.values() if s.to_unit == unit] == [stream_id] else None


@dataclass(frozen=True)
class TearRank:
    path: tuple[str, ...] | None
    cut_off: tuple[str, ...]
    lost: Mapping[str, tuple[str, ...]]

    @property
    def key(self) -> tuple[bool, int, int]:
        return (self.path is not None, len(self.cut_off), sum(len(u) for u in self.lost.values()))


@dataclass(frozen=True)
class TearRanking:
    sides: Sides
    marks: OnceThrough
    candidates: tuple[tuple[str, ...], ...]
    allowed: tuple[tuple[str, ...], ...]
    ranks: Mapping[str, TearRank]

    @property
    def ranked(self) -> bool:
        return self.marks.complete


def rank_tears(
    record: ForkRecord,
    replaced: Mapping[str, completion.Member | None],
    cycles: Sequence[Sequence[str]],
    cap: int | None = None,
) -> TearRanking:
    graph = record.graph
    sides = sides_of(record)
    marks = once_through(graph, cap, sides)
    feeds = fresh_feeds(graph)
    full = fed_units(graph, sides=sides)
    reach = {f: fed_units(graph, feeds=[f], sides=sides) for f in feeds}
    ranks: dict[str, TearRank] = {}

    def rank(stream: str) -> TearRank:
        if stream not in ranks:
            idle = idle_tee(record, stream)
            kept = fed_units(graph, [stream], sides=sides)
            lost: dict[str, tuple[str, ...]] = {}
            for feed in feeds:
                still = fed_units(graph, [stream], [feed], sides)
                gone = tuple(n for n in sides.order if n in reach[feed] and n not in still and n != idle)
                if gone:
                    lost[feed] = gone
            ranks[stream] = TearRank(
                marks.paths.get(stream) if marks.complete else None,
                tuple(n for n in sides.order if n in full and n not in kept and n != idle),
                lost,
            )
        return ranks[stream]

    candidates: list[tuple[str, ...]] = []
    allowed: list[tuple[str, ...]] = []
    for cycle in cycles:
        streams = tuple(s for s in dict.fromkeys(cycle) if not tear_problems(record, s, replaced))
        keys = {s: rank(s).key for s in streams}
        least = min(keys.values(), default=None)
        candidates.append(streams)
        allowed.append(tuple(s for s in streams if keys[s] == least) if marks.complete else streams)
    return TearRanking(sides, marks, tuple(candidates), tuple(allowed), ranks)


def feed_check(
    record: ForkRecord,
    tears: Sequence[str],
    replaced: Mapping[str, completion.Member | None],
    cycles: Sequence[Sequence[str]],
    cap: int | None = None,
) -> tuple[list[str], list[dict[str, Any]]]:
    ranking = rank_tears(record, replaced, cycles, cap)
    sides, marks, allowed = ranking.sides, ranking.marks, ranking.allowed
    on: dict[str, list[int]] = {}
    for i, cycle in enumerate(cycles):
        for stream in dict.fromkeys(cycle):
            on.setdefault(stream, []).append(i)

    choices: list[dict[str, Any]] = []
    if not marks.complete:
        choices.append(
            _choice(
                "tear_check.once_through",
                "not completed",
                f"the walk that marks the streams on a path from a fresh feed to a product that"
                f" passes no unit twice stopped at its cap of {WALK_CAP if cap is None else cap}"
                " steps; the cycles are not ranked, and no tear that can take a Recycle is refused",
                "code",
            )
        )
    unsided = [n for n in sides.order if n in sides.unsided]
    if unsided:
        choices.append(
            _choice(
                "tear_check.sides",
                unsided,
                "these units have two sides, and the build does not give the side of every one of"
                " their streams; each is one node in the paths and the counts, so a path from a"
                " fresh feed to a product, or a fresh feed's reach, through one may cross from one"
                " side to the other",
                "code",
            )
        )

    def crossing(path: Sequence[str]) -> str:
        may = [n for n in dict.fromkeys(sides.into[s] for s in path[:-1]) if n in sides.unsided]
        if not may:
            return ""
        return (
            f" (the build does not give the side of every stream of {may}, so this path may cross"
            " from one side to the other there)"
        )

    across = [n for n in unsided if n in fed_units(record.graph, sides=sides)]
    reach = (
        f" (the build does not give the side of every stream of {across}, so a fresh feed's reach"
        " in these counts may cross from one side to the other there)"
        if across
        else ""
    )

    problems: list[str] = []
    for tear in dict.fromkeys(tears):
        if tear not in on or tear not in ranking.ranks:
            continue
        it = ranking.ranks[tear]
        fit = [i + 1 for i in on[tear] if tear in allowed[i]]
        if fit:
            if it.path is not None:
                choices.append(
                    _choice(
                        f"tear_waiver.{tear}",
                        list(it.path),
                        f"every stream of the cycle(s) {fit} that can take a Recycle lies on a path"
                        " from a fresh feed to a product that passes no unit twice (each side of an"
                        " exchanger or a fired heater counts as a unit of its own where the build"
                        " gives the side of each of its streams); this tear ranks first among them,"
                        f" though it carries the fresh feed {it.path[0]!r} forward to the product"
                        f" {it.path[-1]!r}{crossing(it.path)}",
                        "code",
                    )
                )
            if it.cut_off:
                choices.append(
                    _choice(
                        f"tear_cuts_feed.{tear}",
                        list(it.cut_off),
                        (
                            f"no stream of the cycle(s) {fit} that ranks as high keeps every unit fed;"
                            " this tear cuts the fewest units off, and these units see no fresh feed"
                            f" while the Recycles are open{reach}"
                        )
                        if marks.complete
                        else (
                            "the cycles are not ranked (the walk stopped at its cap); this tear cuts"
                            " these units off from every fresh feed, and they see no fresh feed while"
                            f" the Recycles are open{reach}"
                        ),
                        "code",
                    )
                )
            continue
        parts = []
        if it.path is not None:
            through = [sides.into[s] for s in it.path[:-1]]
            parts.append(
                f"lies on the path from the fresh feed {it.path[0]!r} to the product"
                f" {it.path[-1]!r} through the units {through}, which passes no unit"
                f" twice{crossing(it.path)}"
            )
        counts = []
        if it.cut_off:
            counts.append(f"cuts the fresh feed off from the units {list(it.cut_off)}")
        links = {f: [n for n in nodes if n not in it.cut_off] for f, nodes in it.lost.items()}
        gone = ", and ".join(f"the fresh feed {f!r} off from the units {n}" for f, n in links.items() if n)
        if gone:
            counts.append(f"cuts {gone}, which then only another fresh feed reaches")
        if counts:
            counts[-1] += reach
        parts += counts
        hints = "; ".join(f"of the cycle {i + 1} {list(cycles[i])} tear one of {list(allowed[i])}" for i in on[tear])
        problems.append(
            f"tears: the tear {tear!r} {', and it '.join(parts)}; {FEED_RULE}. {hints[0].upper()}{hints[1:]}"
        )
    return problems, choices


def check_answer(
    answer: Mapping[str, Any], plan: Plan
) -> tuple[dict[str, Any] | ReactorForms | None, list[str]]:
    record, asks, seam = plan.record, plan.asks, plan.seam
    problems: list[str] = []
    choices: list[dict[str, Any]] = []

    if asks.package:
        item = answer.get("package") or {}
        name = str(item.get("name", "")).strip()
        reason = _reason(item, "package", problems)
        try:
            package = seam.resolve_package(name)
        except Exception as error:
            package = None
            problems.append(
                f"package: {name!r} is not accepted ({_short(error)}); answer one of"
                f" {list(seam.package_list)}"
            )
        else:
            choices.append(_choice("package", package, reason, "llm"))
            if plan.cards is not None and plan.cards.package:
                choices[-1]["cards"] = named_cards(item.get("cards"), plan.cards.package)
    else:
        package = plan.copied.package["value"]
        choices.append(dict(plan.copied.package))

    substitute_units: list[dict[str, Any]] = []
    form_stops: dict[str, tuple[str, list[str]]] = {}
    replaced: dict[str, completion.Member] = {}
    seen: set[str] = set()
    taken = record.taken_names()
    for i, item in enumerate(answer.get("substitutions") or []):
        unit = str(item.get("unit_id"))
        where = f"substitutions[{i}] ({unit})"
        if unit in seen:
            problems.append(f"{where}: the unit is answered twice")
            continue
        seen.add(unit)
        if unit not in asks.substitutions:
            problems.append(f"{where}: this unit needs no substitution; answer only {list(asks.substitutions)}")
            continue
        reason = _reason(item, where, problems)
        given_from = str(item.get("from"))
        if given_from != record.types[unit]:
            problems.append(f"{where}: 'from' must be the unit's HYSYS type {record.types[unit]!r}, not {given_from!r}")
            continue
        cold = item.get("cold_shots")
        if not isinstance(cold, list) or not all(isinstance(s, str) for s in cold):
            problems.append(f"{where}: 'cold_shots' must be a list of stream ids")
            continue
        if given_from not in BED_FROM_TYPES:
            if cold:
                problems.append(f"{where}: 'cold_shots' must be empty for a unit that does not become beds")
                continue
        else:
            inlets = record.inlets(unit)
            if len(set(cold)) != len(cold) or any(s not in inlets for s in cold):
                problems.append(f"{where}: 'cold_shots' {cold} must name distinct inlets of the unit, of {inlets}")
                continue
            misfit = cold_shot_misfit(record, unit, cold)
            if misfit is not None:
                form_stops[unit] = (misfit, list(cold))
                continue
        entry: dict[str, Any] = {
            "unit_id": unit,
            "from": given_from,
            "to": [str(t) for t in item.get("to") or []],
        }
        try:
            member = completion.member_for(entry)
        except CompletionError as error:
            problems.append(f"{where}: {_short(error)}")
            continue
        beds = sum(1 for t in member.to_types if t == PLUG_FLOW_TYPE)
        if member.from_type in BED_FROM_TYPES and beds != (2 if cold else 1):
            problems.append(
                f"{where}: with {'the cold shot ' + repr(cold[0]) if cold else 'no cold shot'} the reactor"
                f" becomes {'two beds' if cold else 'one bed'}, not {member.id!r}"
            )
            continue
        streams = item.get("streams")
        if len(member.to_types) > 1:
            found = member_stream_problems(record, unit, streams)
            if found:
                problems.extend(f"{where}: {p}" for p in found)
                continue
            if cold and str(streams["cold_shot"]) != cold[0]:
                problems.append(f"{where}: 'streams' must name as 'cold_shot' the stream {cold[0]!r} of 'cold_shots'")
                continue
            entry["hysys_names"] = _object_names(unit, member, taken)
            entry["streams"] = {role: str(streams[role]) for role in STREAM_ROLES}
        elif streams is not None:
            problems.append(f"{where}: 'streams' must be null for {member.id!r}, a member of one object")
            continue
        if member.from_type in completion.PHASE_OUTLET_TYPES and len(record.outlets(unit)) != 1:
            problems.append(
                f"{where}: {member.id!r} gives one product, and the unit has the outlets"
                f" {record.outlets(unit)}"
            )
            continue
        replaced[unit] = member
        substitute_units.append(entry)
        choices.append(_choice(f"substitution.{unit}", member.id, reason, "llm"))
        if beds:
            choices.append(_choice(f"reactor_beds.{unit}", beds, reason, "llm"))
    missing = [u for u in asks.substitutions if u not in seen]
    if missing:
        problems.append(f"substitutions: no entry for {missing}; each needs one member of the closed list")

    tears: list[dict[str, Any]] = []
    if asks.tears:
        items = list(answer.get("tears") or [])
        ids = [str(item.get("stream_id")) for item in items]
        verdict = completion.check_tears(record.graph, ids)
        if not verdict.every_tear_cuts_a_cycle:
            problems.append(f"tears: {[*verdict.off_cycle, *verdict.unknown]} lie on no cycle of the graph")
        if not verdict.every_cycle_cut:
            uncut = [list(verdict.cycles[i]) for i in verdict.uncut]
            problems.append(f"tears: the cycles {uncut} hold no tear; every cycle needs one")
        recycle_names = set(taken)
        planned = {u: replaced.get(u) for u in asks.substitutions}
        for i, (item, stream) in enumerate(zip(items, ids)):
            reason = _reason(item, f"tears[{i}] ({stream})", problems)
            problems.extend(f"tears[{i}]: {p}" for p in tear_problems(record, stream, planned))
            recycle = _free_name(RECYCLE_NAME, recycle_names)
            tears.append({"stream_id": stream, "recycle_unit": recycle})
            choices.append(_choice(f"tear.{stream}", stream, reason, "llm"))
        found, waived = feed_check(record, ids, planned, verdict.cycles)
        problems.extend(found)
        choices.extend(waived)

    column = asks.column
    item = (answer.get("column") or {}) if asks.column_asked else {}
    reason = _reason(item, f"column {column}", problems) if asks.column_asked else ""
    stages = plan.copied.stages["value"] if plan.copied.stages else item.get("stages")
    feed = plan.copied.feed_stage["value"] if plan.copied.feed_stage else item.get("feed_stage")
    basis = item.get("stages_basis") if asks.stages else plan.copied.basis
    if asks.stages and basis not in asks.bases:
        problems.append(f"column {column}: stages_basis must be one of {list(asks.bases)}, not {basis!r}")
    low, high = seam.stage_range
    counts_ok = all(isinstance(v, int) and not isinstance(v, bool) for v in (stages, feed))
    if not counts_ok:
        problems.append(f"column {column}: stages and feed_stage must be whole numbers, not {stages!r} and {feed!r}")
    else:
        if asks.stages and not low <= stages <= high:
            problems.append(f"column {column}: {stages} stages lie outside the range {low} to {high}")
        if not 1 <= feed <= stages:
            problems.append(f"column {column}: the feed stage {feed} must lie between 1 and the {stages} stages")
    columns: dict[str, Any] = {}
    if counts_ok and basis in STAGE_BASES and not any(p.startswith(f"column {column}:") for p in problems):
        if basis == "theoretical":
            trays, feed_tray = seam.hysys_stages(stages, feed, plan.partial)
        else:
            trays, feed_tray = stages, feed
        if not 1 <= feed_tray <= trays:
            problems.append(
                f"column {column}: {stages} {basis} stages with the feed on {feed} give the"
                f" tray section {trays} trays with the feed on {feed_tray}; choose again"
            )
        reasons = [c["reason"] for c in (plan.copied.stages, plan.copied.feed_stage) if c]
        columns[column] = {
            "stages": stages,
            "feed_stage": feed,
            "stages_basis": basis,
            "reason": "; ".join([*([reason] if reason else []), *reasons]),
            "hysys_stages": trays,
            "hysys_feed_stage": feed_tray,
        }
        column_choices = [
            dict(copied) if copied else _choice(f"column.{column}.{key}", value, reason, "llm")
            for key, value, copied in (
                ("stages", stages, plan.copied.stages),
                ("feed_stage", feed, plan.copied.feed_stage),
            )
        ]
        source = "llm" if asks.stages else plan.copied.stages["source"]
        column_choices.append(
            _choice(f"column.{column}.stages_basis", basis, reason or columns[column]["reason"], source)
        )
        if plan.cards is not None and plan.cards.column:
            named = named_cards(item.get("cards"), plan.cards.column)
            for choice in column_choices:
                if choice["source"] == "llm":
                    choice["cards"] = list(named)
        choices.extend(column_choices)

    required = list(plan.required)
    keys = {completion.component_key(n) for n in required}
    for i, item in enumerate(answer.get("add_species") or []):
        name = str(item.get("name", "")).strip()
        reason = _reason(item, f"add_species[{i}]", problems)
        key = completion.component_key(name)
        if not key:
            problems.append(f"add_species[{i}]: give the species' name as HYSYS lists it")
        elif key in keys:
            problems.append(f"add_species[{i}]: {name!r} is required already")
        else:
            keys.add(key)
            required.append(name)
            choices.append(_choice(f"species.{name}", name, reason, "llm"))
    held = {completion.component_key(n) for n in required}
    lost = [n for n in plan.required if completion.component_key(n) not in held]
    if lost:
        problems.append(f"required: the sheet's species {lost} are missing")

    energy = []
    for unit in record.graph.units:
        member = replaced.get(unit)
        final = member.to_types if member else (record.types[unit],)
        if len(final) == 1 and final[0] in ENERGY_PORT_TYPES:
            energy.append({"unit_id": unit})
    block = {
        "property_package": {"to": package},
        "substitute_units": substitute_units,
        "energy_streams": energy,
        "tears": tears,
    }
    if package is not None:
        try:
            read_block(block)
        except CompletionError as error:
            problems.append(f"the completion block: {_short(error)}")
    if form_stops:
        return (
            ReactorForms(
                message="; ".join(misfit for misfit, _ in form_stops.values()) + "; " + FORM_LIMIT,
                questions=tuple(
                    reactor_form_question(
                        record,
                        unit,
                        f"the reactor's form with the cold shots {cold} that the basis agent reads:"
                        " one adiabatic bed with no cold shot, or two beds with one cold shot between"
                        " the reactor's two inlets and its one product",
                    )
                    for unit, (_, cold) in form_stops.items()
                ),
                problems=tuple(problems),
            ),
            [],
        )
    if problems:
        return None, problems
    return (
        {
            "format": BLOCK_FORMAT,
            "package": package,
            "block": block,
            "required": required,
            "columns": columns,
            "choices": choices,
            "call_id": None,
            "inputs": dict(plan.inputs),
            "fold": fold_entry(record),
        },
        [],
    )


def finalize(draft: Mapping[str, Any], call_id: str) -> dict[str, Any]:
    block = json.loads(json.dumps(draft))
    block["call_id"] = call_id
    for choice in block["choices"]:
        if choice["source"] == "llm":
            choice["call_id"] = call_id
    return block


def open_questions(plan: Plan) -> list[dict[str, Any]]:
    record, asks = plan.record, plan.asks
    questions: list[dict[str, Any]] = []
    if asks.package:
        questions.append(
            {
                "id": QUESTION_PACKAGE,
                "about": "property_package",
                "quantity": "property_package",
                "asked": "the property package, by its name in the package list",
                "candidates": list(plan.seam.package_list),
            }
        )
    for unit in asks.substitutions:
        questions.append(
            {
                "id": QUESTION_SUBSTITUTION.format(unit=unit),
                "about": unit,
                "quantity": None,
                "asked": "a member of the closed list of substitutions for this unit",
                "candidates": [
                    m.id for m in CLOSED_LIST.values() if m.build and m.from_type == record.types[unit]
                ],
            }
        )
    if asks.tears:
        questions.append(
            {
                "id": QUESTION_TEARS,
                "about": "tears",
                "quantity": None,
                "asked": "the streams that together cut every cycle",
                "candidates": [list(c) for c in record.cycles],
            }
        )
    for key, on, template, quantity in (
        ("stages", asks.stages, QUESTION_STAGES, "stage_count"),
        ("feed_stage", asks.feed_stage, QUESTION_FEED_STAGE, "feed_stage"),
    ):
        if on:
            questions.append(
                {
                    "id": template.format(unit=asks.column),
                    "about": asks.column,
                    "quantity": quantity,
                    "asked": f"the column's {key.replace('_', ' ')}, as the tray section counts it",
                    "candidates": [],
                }
            )
    return questions


def _questions_file(
    *,
    run_id: str,
    stop: str,
    message: str,
    questions: list[dict[str, Any]],
    inputs: Mapping[str, Any],
    call_id: str | None = None,
    fallback_reason: str | None = None,
    problems: Sequence[str] = (),
    fold: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "format": QUESTIONS_FORMAT,
        "run_id": run_id,
        "stage": STAGE_DIR,
        "stop": stop,
        "fallback_reason": fallback_reason,
        "call_id": call_id,
        "message": message,
        "problems": list(problems),
        "questions": questions,
        "inputs": dict(inputs),
        "fold": dict(fold) if fold is not None else None,
    }


@dataclass(frozen=True)
class BasisResult:
    exit_code: int
    run_id: str
    path: Path
    stop: str | None
    outcome: AgentOutcome | None


def _inputs(sheet: Sheet, record: ForkRecord) -> dict[str, str | None]:
    return {
        "answers_sha256": sheet.answers_sha256,
        "reactions_sha256": sheet.reactions_sha256,
        "unit_view_sha256": record.hashes["unit_view"],
        "topology_sha256": record.hashes["topology"],
        "fork_input_sha256": record.hashes["fork_input"],
        "build_script_sha256": record.hashes["build_script"],
    }


def _shown_cards(retrieval: Any, parts: Mapping[str, Sequence[int]]) -> PlanCards:
    shown = set(retrieval.ids) if retrieval.block else set()
    return PlanCards(
        retrieval,
        tuple(i for i in card_ids(retrieval, parts["package"]) if i in shown),
        tuple(i for i in card_ids(retrieval, parts["column"]) if i in shown),
    )


def _on_call(plan: Plan, retrieval: Any, cards: PlanCards) -> tuple[Plan, str, dict[str, Any], dict[str, Any]]:
    plan = replace(plan, inputs={**plan.inputs, **card_inputs(retrieval)}, cards=cards)
    return plan, user_prompt(plan), answer_schema(plan), dict(retrieval.record)


def run_basis(
    run_folder: Path,
    answers_path: Path,
    reactions_path: Path | None = None,
    *,
    ctx: AgentContext,
    seam: Seam,
    run_id: str | None = None,
) -> BasisResult:
    folder = Path(run_folder)
    if not folder.is_dir():
        raise BasisInputError(f"no run folder {folder}")
    run_id = run_id or new_run_id()
    out_dir = folder / STAGE_DIR / run_id
    if out_dir.exists():
        raise BasisInputError(f"{out_dir} exists already")
    sheet = load_sheet(answers_path, reactions_path)
    record = load_fork_record(folder, seam, sheet.answers)
    inputs = _inputs(sheet, record)
    fold = fold_entry(record)

    if record.fold_stops:
        first = record.fold_stops[0]
        record_file = _questions_file(
            run_id=run_id,
            stop=first.name,
            message="; ".join(stop.message for stop in record.fold_stops),
            questions=[dict(q) for stop in record.fold_stops for q in stop.questions],
            inputs=inputs,
            fold=fold,
        )
        path = out_dir / QUESTIONS_FILE
        write_json_atomic(path, record_file)
        return BasisResult(EXIT["named_stop"], run_id, path, first.name, None)

    buildable = seam.unit_types | SUBSTITUTED_FROM
    outside = {u: t for u, t in record.types.items() if t not in buildable}
    if outside:
        record_file = _questions_file(
            run_id=run_id,
            stop=STOP_UNIT_TYPE,
            message=(
                f"the fork record holds units of types that the chain cannot build: {outside};"
                " the build stage has value slots for the types of its templates, and D0"
                " substitutes only the types of its closed list"
            ),
            questions=[
                {
                    "id": QUESTION_UNIT_TYPE,
                    "about": sorted(outside),
                    "quantity": None,
                    "asked": "a flowsheet whose units are all of the types the chain builds",
                    "candidates": sorted(buildable),
                }
            ],
            inputs=inputs,
            fold=fold,
        )
        path = out_dir / QUESTIONS_FILE
        write_json_atomic(path, record_file)
        return BasisResult(EXIT["named_stop"], run_id, path, STOP_UNIT_TYPE, None)

    columns = record.columns
    if len(columns) != 1:
        record_file = _questions_file(
            run_id=run_id,
            stop=STOP_COLUMN_COUNT,
            message=(
                f"the fork record holds {len(columns)} columns {columns}; the build stage"
                " takes a case with exactly one column"
            ),
            questions=[
                {
                    "id": QUESTION_COLUMN_COUNT,
                    "about": "columns",
                    "quantity": None,
                    "asked": "a flowsheet with exactly one column: a new reading of the drawing or a case cut to one column",
                    "candidates": columns,
                }
            ],
            inputs=inputs,
            fold=fold,
        )
        path = out_dir / QUESTIONS_FILE
        write_json_atomic(path, record_file)
        return BasisResult(EXIT["named_stop"], run_id, path, STOP_COLUMN_COUNT, None)

    if seam.column_feeds is not None:
        feeds_stop = seam.column_feeds(record.build)
        if feeds_stop is not None:
            record_file = _questions_file(
                run_id=run_id,
                stop=feeds_stop.name,
                message=feeds_stop.message,
                questions=[dict(q) for q in feeds_stop.questions],
                inputs=inputs,
                fold=fold,
            )
            path = out_dir / QUESTIONS_FILE
            write_json_atomic(path, record_file)
            return BasisResult(EXIT["named_stop"], run_id, path, feeds_stop.name, None)

    loops = reactor_loops(record)
    if loops:
        record_file = _questions_file(
            run_id=run_id,
            stop=STOP_REACTOR_FORM,
            message="; ".join(
                f"the reactor {unit!r} has an outlet that comes back into it through the streams"
                f" {streams} (an interstage cooler, for example); the closed list builds such a"
                " reactor as one adiabatic bed or as two beds with one cold shot between them, and"
                " neither form has a loop through the reactor"
                for unit, streams in loops.items()
            ),
            questions=[
                reactor_form_question(
                    record,
                    unit,
                    "the reactor's form without a loop through it: one adiabatic bed, or two beds"
                    " with one cold shot between them",
                )
                for unit in loops
            ],
            inputs=inputs,
            fold=fold,
        )
        path = out_dir / QUESTIONS_FILE
        write_json_atomic(path, record_file)
        return BasisResult(EXIT["named_stop"], run_id, path, STOP_REACTOR_FORM, None)

    before = dict.fromkeys(u for u in record.graph.units if record.types[u] in SUBSTITUTED_FROM)
    bare = [
        i for i, found in enumerate(rank_tears(record, before, record.cycles).candidates) if not found
    ] if record.cycles else []
    if bare:
        record_file = _questions_file(
            run_id=run_id,
            stop=STOP_NO_TEAR,
            message=" | ".join(
                f"no stream of the cycle {i + 1} {list(record.cycles[i])} can take a Recycle: "
                + "; ".join(
                    p
                    for s in dict.fromkeys(record.cycles[i])
                    for p in tear_problems(record, s, before, "stream")
                )
                for i in bare
            ),
            questions=[
                {
                    "id": QUESTION_CYCLE_TEAR.format(n=i + 1),
                    "about": list(record.cycles[i]),
                    "quantity": None,
                    "asked": (
                        "a flowsheet in which a stream of this cycle can take a Recycle (one that"
                        " enters a unit that stays, through a single inlet or through the feeds of a"
                        f" {' or '.join(sorted(FEED_COLLECTION_TYPES))}): a new reading of the"
                        " drawing or a changed case"
                    ),
                    "candidates": [],
                }
                for i in bare
            ],
            inputs=inputs,
            fold=fold,
        )
        path = out_dir / QUESTIONS_FILE
        write_json_atomic(path, record_file)
        return BasisResult(EXIT["named_stop"], run_id, path, STOP_NO_TEAR, None)

    column = columns[0]
    partial = str(seam.condenser_type(record.build, column, sheet.answers)) == "partial"
    try:
        copied = copy_from_sheet(sheet, record, column, seam, partial)
    except SheetStop as stop:
        record_file = _questions_file(
            run_id=run_id,
            stop=stop.name,
            message=stop.message,
            questions=stop.questions,
            inputs=inputs,
            fold=fold,
        )
        path = out_dir / QUESTIONS_FILE
        write_json_atomic(path, record_file)
        return BasisResult(EXIT["named_stop"], run_id, path, stop.name, None)
    required_base = sheet_species(sheet)
    asks = asks_for(record, copied, column)
    plan = Plan(
        record=record,
        sheet=sheet,
        seam=seam,
        copied=copied,
        asks=asks,
        required=tuple(required_base),
        partial=partial,
        inputs=inputs,
    )
    retrievals, budget = None, BASIS_BUDGET_S
    if cards_on(ctx, AGENT):
        start = wall_clock()
        queries, parts = card_queries(asks, record.types[column])
        retrieval = None
        try:
            system = system_prompt(cards=True)
            retrieval = retrieve_cards(ctx, AGENT, queries)
            plan, user, schema, retrievals = _on_call(plan, retrieval, _shown_cards(retrieval, parts))
        except Exception as error:  # noqa: BLE001 - a retrieval never fails a run
            failed = failed_retrieval(error, len(queries), retrieval)
            system = with_card_lines_where_read(INSTRUCTIONS.read_text(encoding="utf-8"), CARD_INSTRUCTIONS)
            plan, user, schema, retrievals = _on_call(plan, failed, PlanCards(failed, (), ()))
        inputs = plan.inputs
        budget -= wall_clock() - start
    else:
        system, user, schema = system_prompt(), user_prompt(plan), answer_schema(plan)
    outcome = run_agent(
        agent=AGENT,
        ctx=ctx,
        system_prompt=system,
        user_prompt=user,
        schema=schema,
        schema_name=SCHEMA_NAME,
        validate=lambda parsed: check_answer(parsed, plan),
        fallback=lambda reason: None,
        budget_s=budget,
        retrievals=retrievals,
    )
    if outcome.source != "llm":
        last = list(outcome.errors[-1]) if outcome.errors else []
        record_file = _questions_file(
            run_id=run_id,
            stop=STOP_AGENT,
            message=(
                f"the basis agent gave no accepted answer ({outcome.fallback_reason}, after"
                f" {outcome.tries} tries); the stage has no fallback in code"
            ),
            questions=open_questions(plan),
            inputs=inputs,
            fold=fold,
            call_id=outcome.call_id,
            fallback_reason=outcome.fallback_reason,
            problems=last,
        )
        path = out_dir / QUESTIONS_FILE
        write_json_atomic(path, record_file)
        return BasisResult(EXIT["named_stop"], run_id, path, STOP_AGENT, outcome)

    if isinstance(outcome.value, ReactorForms):
        record_file = _questions_file(
            run_id=run_id,
            stop=STOP_REACTOR_FORM,
            message=outcome.value.message,
            questions=[dict(q) for q in outcome.value.questions],
            inputs=inputs,
            fold=fold,
            call_id=outcome.call_id,
            problems=outcome.value.problems,
        )
        path = out_dir / QUESTIONS_FILE
        write_json_atomic(path, record_file)
        return BasisResult(EXIT["named_stop"], run_id, path, STOP_REACTOR_FORM, outcome)

    path = out_dir / BLOCK_FILE
    write_json_atomic(path, finalize(outcome.value, outcome.call_id))
    return BasisResult(EXIT["ok"], run_id, path, None, outcome)


def main(
    argv: Sequence[str] | None = None,
    *,
    seam: Seam | None = None,
    call: Callable[..., Any] | None = None,
    handbook: Callable[..., Any] | None = None,
) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m sketch2sim.optim.agents.basis_agent",
        description="Stage basis: the basis agent completes the simulation basis (STRUCTURE.md 4.3).",
    )
    parser.add_argument("--run-folder", required=True, type=Path)
    parser.add_argument("--answers", required=True, type=Path)
    parser.add_argument("--reactions", type=Path, default=None)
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
    if args.cards and AGENT not in WIRED_CARD_AGENTS:
        print(
            f"basis: refused input: --cards {AGENT}: the basis agent's handbook cards are not wired in this"
            " build (_harness.WIRED_CARD_AGENTS; step 1 of briefs/HANDBOOK_RAG_2026-12-04.md)",
            file=sys.stderr,
        )
        return EXIT["refused"]
    ctx = AgentContext(
        log_dir=args.run_folder / "agents", live=args.live_llm, call=call, cards=args.cards, handbook=handbook
    )
    try:
        result = run_basis(
            args.run_folder,
            args.answers,
            args.reactions,
            ctx=ctx,
            seam=seam if seam is not None else load_seam(),
        )
    except BasisInputError as error:
        print(f"basis: refused input: {error}", file=sys.stderr)
        return EXIT["refused"]
    except Exception as error:
        traceback.print_exc()
        print(f"basis: error: {type(error).__name__}: {_short(error)}", file=sys.stderr)
        return EXIT["error"]
    outcome = result.outcome
    print(
        f"basis: run {result.run_id}: exit {result.exit_code}"
        + (f", named stop {result.stop}" if result.stop else ", block written")
        + (
            f"; call {outcome.call_id}: source {outcome.source}, tries {outcome.tries}"
            + (f", fallback {outcome.fallback_reason}" if outcome.fallback_reason else "")
            if outcome is not None
            else "; no call"
        )
    )
    print(f"basis: wrote {result.path}")
    if not (args.run_folder / FORK_INPUT).is_file():
        print("basis: fork/fork_input.json is absent: its hash is null; this run is bench only")
    return result.exit_code


if __name__ == "__main__":
    raise SystemExit(main())
