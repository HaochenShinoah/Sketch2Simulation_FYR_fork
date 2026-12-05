"""K-S2's checker of the three handbook card files (the page
``docs/optimization/sprint/briefs/HANDBOOK_RAG_2026-12-04.md``, section 7, K-S2's row, task
(3); section 2, items 1, 3, 11 and 12).

    python tools/sprint/check_handbook_cards.py [--cards CSV] [--sources CSV] [--left-out CSV]

It reads ``sketch2sim/optim/agents/handbook_cards.csv`` (the cards),
``handbook_sources.csv`` (the fixed list of tables and lists a card may come from) and
``handbook_left_out.csv`` (the rules of a listed table or list that hold no card, with their
reasons); by default the three files of the tree it stands in. It prints one line per problem
and a last line with the counts, and exits 0 when it finds no problem, 1 when it finds one
(a missing file is a problem), and 2 when K-S1's module cannot be imported or the command line
is wrong (argparse).

What it checks:

- each file has the page's columns, in the page's order;
- the fixed list: a source and a locator prefix on every line, no entry twice, no prefix that
  covers another prefix of the same source, whole-number counts with ``cards`` +
  ``left_out`` at most ``rules_in_the_book``, and a note that agrees with the counts
  ("not yet carded" when no rule is carded or left out, "carded whole" when ``cards`` +
  ``left_out`` = ``rules_in_the_book``, "carded in part" in between), which may end with
  one remark after "; " (amendment 127: a count that is not yet recounted at the book);
- every card: an id of the shape ``AA-NN`` (or ``AA-NNN``), used once; ``unit_kind`` and
  ``topic`` on K-S1's closed lists; a sentence of one line within the longest sentence,
  ending with a full stop, with no second sentence in it, and naming neither the book's
  author nor a table or list of the fixed list nor a page; a quantity name; a unit (``-``
  when the card holds no number); numbers that are finite, ``low`` below ``high`` and
  ``typical`` between them; the marker ``DEFAULT``; a source of the fixed list and a
  locator that names the table or list, the rule's number in it and the page
  (``<locator_prefix> <rule label>[ (remark)]; PDF p. <page>``); one page for all the cards
  of one rule;
- every rule left out: a source and a locator of the same form, a reason of the page's
  closed list (section 2, item 11, with the reason that the advising session added on
  4 December for a printed figure that fails a check of its units, and the one that
  amendment 133 added for a printed figure that contradicts another figure of the same table
  or list), no rule twice, no rule
  that also holds a card. A left-out row whose label carries a remark in brackets leaves out
  one part of a rule, the part that its remark names (a figure of a rule whose other figures
  stand on cards): it stands only beside a card of that rule, each part once, and never
  beside a row that leaves the whole rule out;
- the counts of the fixed list: ``cards`` is the number of the entry's rules that hold a
  card (one rule may give several cards), ``left_out`` the number of its rules left out
  whole (a part left out leaves its rule among those that hold a card).

Every rule by which K-S1's loader refuses a file or a card is a problem here too (K-S1's note,
Requests to K-S2, item 6), so that no card passes this checker and is then dropped by the
loader: a text, a quantity, a unit, a source or a locator holds no line break of any kind that
Python's ``str.splitlines`` knows; no card has the source and the locator of a row of the file
of rules left out; and the command passes K-S1's ``MAX_CARDS_IN_FILE``, the most cards that
the loader takes in one file.

It holds no list of species, processes or products (``RULES.md`` rule 19): that a card names
none is checked by K-S2's second reader, card by card, and by P-S1's audit of the bench names.

The closed lists and the longest sentence are arguments of :func:`check_files`. The command
imports them from ``sketch2sim/optim/agents/handbook.py`` (K-S1's ``UNIT_KINDS``,
``TOPICS`` and ``MAX_SENTENCE_CHARS``) through a lazy import from the tree it stands in, and
refuses to run (exit 2) without that module. A run on the real card files counts only on a
tree that holds both K-S1's and K-S2's heads (the page, section 7, K-S2's row).
"""

from __future__ import annotations

import argparse
import csv
import io
import math
import re
import sys
from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
AGENTS = REPO / "sketch2sim" / "optim" / "agents"
CARDS_CSV = AGENTS / "handbook_cards.csv"
SOURCES_CSV = AGENTS / "handbook_sources.csv"
LEFT_OUT_CSV = AGENTS / "handbook_left_out.csv"

CARD_COLUMNS = (
    "card_id",
    "unit_kind",
    "topic",
    "text",
    "quantity",
    "unit",
    "low",
    "high",
    "typical",
    "source",
    "locator",
    "marker",
)
SOURCE_COLUMNS = ("source", "locator_prefix", "rules_in_the_book", "cards", "left_out", "note")
LEFT_OUT_COLUMNS = ("source", "locator", "reason")

MARKER = "DEFAULT"
NO_UNIT = "-"
"""The unit of a card that holds no number."""
NOTE_NONE, NOTE_PART, NOTE_WHOLE = "not yet carded", "carded in part", "carded whole"
NOTE_REMARK = "; "
"""What parts a note's state from its one remark (amendment 127)."""
REASONS = (
    "names a process, a product or a reacting species",
    "stated for the process of the development bench",
    "the reactor form",
    "copied from the user's sheet",
    "hit of the audit of the bench names",
    "not a rule for design",
    "the printed figure fails a check of its units",
    "the printed figure contradicts another figure of the same table or list",
)
"""The closed list of reasons of ``handbook_left_out.csv`` (the page, section 2, item 11). The
last but one was added by the advising session's ruling of 4 December, 19:19 UTC: no card states
a figure that the book does not print, so a printed figure whose number or unit basis fails a
check of units is left out, never corrected. The last was added by amendment 133 (133.5,
item 1) for a figure whose units are sound and which cannot hold beside another figure that the
same rule, table or list prints: it is left out too, never corrected."""

CARD_ID = re.compile(r"^[A-Z]{2}-[0-9]{2,3}$")
QUANTITY = re.compile(r"^[a-z][a-z0-9_.]{0,63}$")
MAX_UNIT_CHARS = 64
_WORD = r"[A-Za-z0-9][A-Za-z0-9,.\-]*"
RULE_LABEL = re.compile(rf"^(?:{_WORD} )*rule [A-Za-z0-9][A-Za-z0-9.()\-]*$")
"""A rule's label: ``rule 4``, ``rule 4a``, ``rule II.C.1a(3)(a)``, or ``rule N`` after the
words of a sub-heading under which the table numbers again (``pressure vessels rule 3``)."""
NOTE_LABEL = re.compile(r"^note(?: [a-z0-9]+)?$")
"""A note or footnote under a table: ``note`` or ``note a``."""
ROW_LABEL = re.compile(r"^[a-z]+(?: [a-z]+)*$")
"""A named row of a table that has no number (``criteria``)."""
LOCATOR_END = re.compile(r"^(?P<body>.+); PDF p\. (?P<page>[1-9][0-9]{0,3})$")
REMARK = re.compile(r"^(?P<label>.+?)(?: \((?P<remark>[^()]+)\))?$")
SECOND_SENTENCE = re.compile(r"[.!?][\"')\]]*\s+[A-Z]")
AUTHOR = re.compile(r"(?:^|adapted from )([A-Z][A-Za-z\-]+)")
ADAPTED_END = re.compile(r" \(adapted from [^()]*\)$")
"""The end of a source string that names a table's own source (cut off by :func:`_book`)."""
LOCATOR_WORDS = re.compile(r"\b(?:Tables?|Sections?|Figures?|Chapters?|Examples?|Problems?|Appendix) (?:[A-Z]\.?)?[0-9]+")
"""A table, a section, a figure, a chapter, an example, a problem or an appendix named with
its number: a locator, which a card's sentence never holds."""


@dataclass(frozen=True)
class Entry:
    """One line of the fixed list."""

    line: int
    source: str
    prefix: str
    rules: int
    cards: int
    left_out: int
    note: str


@dataclass(frozen=True)
class Located:
    """A locator read against the fixed list: its entry, its rule's label, its page and the
    remark in brackets after the label (None when it has none)."""

    entry: Entry
    label: str
    page: int
    remark: str | None = None

    @property
    def rule(self) -> tuple[str, str, str]:
        return (self.entry.source, self.entry.prefix, self.label)


@dataclass
class Report:
    problems: list[str] = field(default_factory=list)
    cards: int = 0
    carded_rules: int = 0
    left_out_rules: int = 0
    left_out_parts: int = 0
    entries: int = 0
    rules: int = 0

    def summary(self) -> str:
        parts = f" {self.left_out_parts} parts of carded rules left out;" if self.left_out_parts else ""
        return (
            f"{self.cards} cards from {self.carded_rules} rules; {self.left_out_rules} rules left out;{parts}"
            f" {self.entries} tables and lists on the fixed list with {self.rules} rules;"
            f" {len(self.problems)} problems"
        )


def _rows(path: Path, columns: tuple[str, ...], report: Report) -> list[tuple[int, dict[str, str]]] | None:
    """The rows of a CSV file with their line numbers, or None (with a problem) when the file
    cannot be read or its columns are not ``columns``."""
    name = path.name
    try:
        text = path.read_bytes().decode("utf-8-sig")
    except FileNotFoundError:
        report.problems.append(f"{name}: missing")
        return None
    except (OSError, UnicodeDecodeError) as error:
        report.problems.append(f"{name}: not readable ({type(error).__name__})")
        return None
    reader = csv.DictReader(io.StringIO(text, newline=""))
    try:
        if tuple(reader.fieldnames or ()) != columns:
            report.problems.append(f"{name}: the columns must be {', '.join(columns)}")
            return None
        rows = []
        for raw in reader:
            if None in raw or any(value is None for value in raw.values()):
                report.problems.append(f"{name} line {reader.line_num}: {len(columns)} fields expected")
                return None
            rows.append((reader.line_num, dict(raw)))
    except csv.Error as error:
        report.problems.append(f"{name}: not a CSV file ({error})")
        return None
    return rows


def _one_line(text: str) -> bool:
    """Whether ``text`` is one line that is not blank: no line break of any kind that
    ``str.splitlines`` knows (the line feed, the carriage return, the next-line character, the
    line and paragraph separators, the form feed and the others), as K-S1's loader reads it."""
    return text.splitlines() == [text] and bool(text.strip())


def _count(text: str) -> int | None:
    return int(text) if re.fullmatch(r"0|[1-9][0-9]*", text) else None


def _number(text: str) -> float | None | str:
    """The number of a field: None when blank, a float, or the problem as a string."""
    if text == "":
        return None
    try:
        value = float(text)
    except ValueError:
        return f"{text!r} is not a number"
    if not math.isfinite(value):
        return f"{text!r} is not finite"
    return value


def _covers(prefix: str, other: str) -> bool:
    """Whether a locator that starts with ``other`` may also be read as one of ``prefix``
    (K-S1's loader takes a prefix at a boundary: the next character is no letter, no digit
    and no dot)."""
    if prefix == other or not other.startswith(prefix):
        return False
    following = other[len(prefix)]
    return not (following.isalnum() or following == ".")


def _book(source: str) -> str:
    """The book of a source: one book may stand under two source strings, plain and with the
    table's own source at the end ("(adapted from ...)"), so an entry is the same entry under
    both."""
    return ADAPTED_END.sub("", source)


def read_entries(
    rows: Iterable[tuple[int, dict[str, str]]], report: Report, name: str = SOURCES_CSV.name
) -> list[Entry]:
    entries: list[Entry] = []
    seen: set[tuple[str, str]] = set()
    for line, row in rows:
        where = f"{name} line {line}"
        source, prefix, note = row["source"], row["locator_prefix"], row["note"]
        if not (_one_line(source) and _one_line(prefix)) or source != source.strip() or prefix != prefix.strip():
            report.problems.append(
                f"{where}: a blank source or locator_prefix, one of more than one line, or a space at its start or end"
            )
            continue
        counts = [_count(row[column]) for column in ("rules_in_the_book", "cards", "left_out")]
        if None in counts:
            report.problems.append(f"{where}: rules_in_the_book, cards and left_out must be whole numbers")
            continue
        rules, cards, left_out = counts
        if rules < 1:
            report.problems.append(f"{where}: rules_in_the_book must be at least 1")
        if cards + left_out > rules:
            report.problems.append(f"{where}: cards + left_out ({cards + left_out}) is more than rules_in_the_book ({rules})")
        expected = NOTE_NONE if cards + left_out == 0 else NOTE_WHOLE if cards + left_out == rules else NOTE_PART
        state, _, remark = note.partition(NOTE_REMARK)
        if state != expected or (NOTE_REMARK in note and not (_one_line(remark) and remark == remark.strip())):
            report.problems.append(
                f"{where}: the note must be {expected!r} for these counts, with at most one remark after"
                f" {NOTE_REMARK!r}, not {note!r}"
            )
        if (_book(source), prefix) in seen:
            report.problems.append(f"{where}: {prefix!r} of this book stands twice")
            continue
        seen.add((_book(source), prefix))
        entries.append(Entry(line, source, prefix, rules, cards, left_out, note))
    for entry in entries:
        for other in entries:
            if _book(entry.source) == _book(other.source) and _covers(entry.prefix, other.prefix):
                report.problems.append(
                    f"{name} line {other.line}: the prefix {entry.prefix!r} of line {entry.line} covers {other.prefix!r}"
                )
    return entries


def locate(source: str, locator: str, entries: Sequence[Entry]) -> Located | str:
    """The entry, the rule's label and the page of a locator, or the problem as a string."""
    if not (_one_line(source) and _one_line(locator)):
        return "a blank source or locator, or one of more than one line"
    matched = LOCATOR_END.match(locator)
    if not matched:
        return "the locator must end with '; PDF p. <page>'"
    body, page = matched["body"], int(matched["page"])
    same_source = [entry for entry in entries if entry.source == source]
    if not same_source:
        return "the source is not a source of the fixed list"
    candidates = [entry for entry in same_source if body.startswith(entry.prefix + " ")]
    if not candidates:
        return "the locator does not start with a locator_prefix of its source on the fixed list, followed by one space"
    entry = max(candidates, key=lambda candidate: len(candidate.prefix))
    rest = REMARK.match(body[len(entry.prefix) + 1 :])
    label = rest["label"] if rest else ""
    is_rule = bool(RULE_LABEL.match(label))
    is_note = bool(NOTE_LABEL.match(label))
    is_row = bool(ROW_LABEL.match(label)) and "rule" not in label.split()
    if not (is_rule or is_note or is_row):
        return (
            f"the label {label!r} does not name the rule's number ('rule <n>', after the words of a"
            " sub-heading where the table numbers again), a note ('note' or 'note <letter>') or a named row"
        )
    return Located(entry, label, page, rest["remark"] if rest else None)


def _authors(entries: Iterable[Entry]) -> set[str]:
    """The authors' names in the fixed list's sources (the first word, and the name after
    'adapted from'), which no card's sentence names."""
    names: set[str] = set()
    for entry in entries:
        names.update(match.group(1) for match in AUTHOR.finditer(entry.source))
    return names


def _text_problem(text: str, max_chars: int, authors: set[str], prefixes: set[str]) -> str | None:
    if not _one_line(text) or text != text.strip():
        return "the text is blank, of more than one line, or has a space at its start or end"
    if len(text) > max_chars:
        return f"the text has {len(text)} characters (at most {max_chars})"
    if not text.endswith("."):
        return "the text must end with a full stop"
    if SECOND_SENTENCE.search(text[:-1]):
        return "the text holds more than one sentence"
    for name in sorted(authors):
        if re.search(rf"\b{re.escape(name)}\b", text):
            return f"the text names the book ({name})"
    for prefix in sorted(prefixes):
        if re.search(rf"{re.escape(prefix)}(?![A-Za-z0-9]|\.[0-9])", text):
            return f"the text names a table or list of the fixed list ({prefix})"
    if LOCATOR_WORDS.search(text):
        return "the text names a table, a section, a figure, an example or a problem of a book"
    if re.search(r"PDF p\b|\bp\. ?[0-9]|\bpages? [0-9]", text):
        return "the text names a page"
    return None


def check_files(
    cards_csv: Path | str = CARDS_CSV,
    sources_csv: Path | str = SOURCES_CSV,
    left_out_csv: Path | str = LEFT_OUT_CSV,
    *,
    unit_kinds: Iterable[str],
    topics: Iterable[str],
    max_sentence_chars: int,
    max_cards: int | None = None,
) -> Report:
    """Check the three files against the closed lists and the longest sentence given, and,
    when ``max_cards`` is given, against the most cards that K-S1's loader takes in one file."""
    report = Report()
    unit_kinds, topics = frozenset(unit_kinds), frozenset(topics)
    source_rows = _rows(Path(sources_csv), SOURCE_COLUMNS, report)
    card_rows = _rows(Path(cards_csv), CARD_COLUMNS, report)
    left_rows = _rows(Path(left_out_csv), LEFT_OUT_COLUMNS, report)
    if source_rows is None or card_rows is None or left_rows is None:
        return report
    entries = read_entries(source_rows, report, Path(sources_csv).name)
    report.entries = len(entries)
    report.rules = sum(entry.rules for entry in entries)
    authors = _authors(entries)
    prefixes = {entry.prefix for entry in entries}

    cards_name = Path(cards_csv).name
    if not card_rows:  # K-S1's loader refuses such a file as a whole: no card is shown
        report.problems.append(f"{cards_name}: no card in the file, and K-S1's loader would refuse it as a whole")
    if max_cards is not None and len(card_rows) > max_cards:
        report.problems.append(
            f"{cards_name}: {len(card_rows)} cards, more than the {max_cards} that K-S1's loader takes in one file"
        )
    carded: dict[tuple[str, str, str], list[str]] = defaultdict(list)
    pages: dict[tuple[str, str, str], set[int]] = defaultdict(set)
    ids: dict[str, int] = {}
    card_keys: dict[tuple[str, str], str] = {}
    for line, row in card_rows:
        card_keys.setdefault((row["source"].strip(), row["locator"].strip()), row["card_id"])
        card_id = row["card_id"]
        where = f"{cards_name} line {line} ({card_id or 'no id'})"
        report.cards += 1
        problems: list[str] = []
        if not CARD_ID.fullmatch(card_id):
            problems.append(f"the card_id {card_id!r} is not of the shape AA-NN")
        elif card_id in ids:
            problems.append(f"the card_id is used on line {ids[card_id]} already")
        else:
            ids[card_id] = line
        if row["unit_kind"] not in unit_kinds:
            problems.append(f"the unit_kind {row['unit_kind']!r} is not on the closed list")
        if row["topic"] not in topics:
            problems.append(f"the topic {row['topic']!r} is not on the closed list")
        text_problem = _text_problem(row["text"], max_sentence_chars, authors, prefixes)
        if text_problem:
            problems.append(text_problem)
        if not QUANTITY.fullmatch(row["quantity"]):
            problems.append(f"the quantity {row['quantity']!r} is not a name (small letters, digits, '_' and '.')")
        numbers = {column: _number(row[column]) for column in ("low", "high", "typical")}
        for column, value in numbers.items():
            if isinstance(value, str):
                problems.append(f"{column} {value}")
        low, high, typical = (value if isinstance(value, float) else None for value in numbers.values())
        unit = row["unit"]
        if not _one_line(unit) or unit != unit.strip() or len(unit) > MAX_UNIT_CHARS:
            problems.append("the unit is blank, of more than one line or too long")
        elif all(value is None for value in numbers.values()) and unit != NO_UNIT:
            problems.append(f"a card that holds no number must have the unit {NO_UNIT!r}")
        if low is not None and high is not None and not low < high:
            problems.append("low must be below high")
        if typical is not None and ((low is not None and typical < low) or (high is not None and typical > high)):
            problems.append("typical must lie between low and high")
        if row["marker"] != MARKER:
            problems.append(f"the marker must be {MARKER}")
        located = locate(row["source"], row["locator"], entries)
        if isinstance(located, str):
            problems.append(located)
        else:
            carded[located.rule].append(card_id)
            pages[located.rule].add(located.page)
        report.problems.extend(f"{where}: {problem}" for problem in problems)
    for rule, rule_pages in pages.items():
        if len(rule_pages) > 1:
            report.problems.append(
                f"{cards_name}: the cards of {rule[1]} {rule[2]} ({', '.join(carded[rule])}) name the pages {sorted(rule_pages)}"
            )

    left_name = Path(left_out_csv).name
    left_out: dict[tuple[str, str, str], int] = {}
    parts: dict[tuple[str, str, str, str], int] = {}
    for line, row in left_rows:
        where = f"{left_name} line {line}"
        if row["reason"] not in REASONS:
            report.problems.append(f"{where}: the reason {row['reason']!r} is not of the closed list")
        located = locate(row["source"], row["locator"], entries)
        if isinstance(located, str):
            report.problems.append(f"{where}: {located}")
            continue
        if located.remark is not None:  # one part of a rule whose other parts hold cards
            part = (*located.rule, located.remark)
            if part in parts:
                report.problems.append(f"{where}: the part stands on line {parts[part]} already")
                continue
            parts[part] = line
            if located.rule not in carded:
                report.problems.append(
                    f"{where}: a part of a rule is left out only beside a card of that rule;"
                    " a rule with no card is left out whole, with no remark"
                )
            same = card_keys.get((row["source"].strip(), row["locator"].strip()))
            if same is not None:
                report.problems.append(
                    f"{where}: the card {same} has this source and this locator, and K-S1's loader would drop it"
                )
            continue
        if located.rule in left_out:
            report.problems.append(f"{where}: the rule stands on line {left_out[located.rule]} already")
            continue
        left_out[located.rule] = line
        if located.rule in carded:
            report.problems.append(f"{where}: the rule also holds the cards {', '.join(carded[located.rule])}")
    for part, line in parts.items():
        if part[:3] in left_out:
            report.problems.append(
                f"{left_name} line {line}: the rule is left out whole on line {left_out[part[:3]]}, and a part of it here"
            )

    report.carded_rules = len(carded)
    report.left_out_rules = len(left_out)
    report.left_out_parts = len(parts)
    sources_name = Path(sources_csv).name
    for entry in entries:
        holding = sum(1 for rule in carded if rule[:2] == (entry.source, entry.prefix))
        left = sum(1 for rule in left_out if rule[:2] == (entry.source, entry.prefix))
        if (holding, left) != (entry.cards, entry.left_out):
            report.problems.append(
                f"{sources_name} line {entry.line} ({entry.prefix}): the files give cards {holding} and left_out {left},"
                f" the fixed list {entry.cards} and {entry.left_out}"
            )
        if holding + left > entry.rules:
            report.problems.append(
                f"{sources_name} line {entry.line} ({entry.prefix}): {holding + left} rules carded or left out,"
                f" more than its {entry.rules}"
            )
    return report


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check the three handbook card files (K-S2).")
    parser.add_argument("--cards", type=Path, default=CARDS_CSV, help="the card file")
    parser.add_argument("--sources", type=Path, default=SOURCES_CSV, help="the fixed list")
    parser.add_argument("--left-out", type=Path, default=LEFT_OUT_CSV, help="the rules left out")
    args = parser.parse_args(argv)
    added = str(REPO) not in sys.path
    if added:  # taken out again below, so that a caller's sys.path is left as it was
        sys.path.insert(0, str(REPO))
    try:  # lazy: K-S1's module, so that the closed lists are the tree's own
        from sketch2sim.optim.agents import handbook

        unit_kinds = tuple(handbook.UNIT_KINDS)
        topics = tuple(handbook.TOPICS)
        max_sentence_chars = int(handbook.MAX_SENTENCE_CHARS)
        max_cards = getattr(handbook, "MAX_CARDS_IN_FILE", None)
        max_cards = None if max_cards is None else int(max_cards)
    except Exception as error:  # noqa: BLE001 - any failure of the import refuses the run
        print(
            "refused: the closed lists come from sketch2sim/optim/agents/handbook.py (K-S1's), which"
            f" cannot be used here ({type(error).__name__}: {error})",
            file=sys.stderr,
        )
        return 2
    finally:
        if added and str(REPO) in sys.path:
            sys.path.remove(str(REPO))
    report = check_files(
        args.cards,
        args.sources,
        args.left_out,
        unit_kinds=unit_kinds,
        topics=topics,
        max_sentence_chars=max_sentence_chars,
        max_cards=max_cards,
    )
    for problem in report.problems:
        print(problem)
    print(report.summary())
    return 1 if report.problems else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
