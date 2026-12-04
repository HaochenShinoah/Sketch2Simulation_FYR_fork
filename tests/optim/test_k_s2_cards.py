"""K-S2's checker of the handbook card files, ``tools/sprint/check_handbook_cards.py`` (the
page ``briefs/HANDBOOK_RAG_2026-12-04.md``, section 7, K-S2's row, task (3)).

The tests write made-up card files into a temporary folder and pass fixture lists in place of
K-S1's closed lists, so they run on K-S2's branch, which does not hold K-S1's module. The two
tests at the end run only where ``sketch2sim/optim/agents/handbook.py`` (K-S1's) can be
imported: the command with K-S1's lists, and the tree's own three card files.
"""

from __future__ import annotations

import csv
import importlib.util
import io
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
CHECKER = ROOT / "tools" / "sprint" / "check_handbook_cards.py"
HANDBOOK_PY = ROOT / "sketch2sim" / "optim" / "agents" / "handbook.py"


def _load_checker():
    spec = importlib.util.spec_from_file_location("k_s2_check_handbook_cards", CHECKER)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


check = _load_checker()

UNIT_KINDS = ("column", "heater", "any")
TOPICS = ("stage_count", "outlet_temperature", "general")
MAX_CHARS = 120

BOOK = "Testbook et al. (2000) Rules for tests"
OTHER = "Otherbook (1999) More rules for tests (adapted from Elder 1990)"

SOURCES = [
    (BOOK, "Table 1.1", "3", "1", "1", "carded in part"),
    (BOOK, "Table 1.11", "2", "1", "1", "carded whole"),
    (OTHER, "List of rules", "4", "0", "0", "not yet carded"),
]
CARDS = [
    ("AA-01", "column", "stage_count", "A made-up rule for tests: use about twice a made-up count.",
     "made_up_ratio", "-", "", "", "2", BOOK, "Table 1.1 rule 2; PDF p. 10", "DEFAULT"),
    ("AA-02", "heater", "outlet_temperature", "A made-up heater limit for tests lies below 300 °C.",
     "made_up_limit", "C", "", "300", "", BOOK, "Table 1.1 rule 2 (a made-up remark); PDF p. 10", "DEFAULT"),
    ("AA-03", "any", "general", "A made-up qualitative rule for tests, with a comma.",
     "made_up_choice", "-", "", "", "", BOOK, "Table 1.11 rule 1; PDF p. 11", "DEFAULT"),
]
LEFT_OUT = [
    (BOOK, "Table 1.1 note a; PDF p. 10", "not a rule for design"),
    (BOOK, "Table 1.11 rule 2; PDF p. 11", "names a process, a product or a reacting species"),
]


def _write(path: Path, columns, rows) -> Path:
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(columns)
    writer.writerows(rows)
    path.write_bytes(out.getvalue().encode("utf-8"))
    return path


def _files(tmp_path: Path, cards=CARDS, sources=SOURCES, left_out=LEFT_OUT):
    return (
        _write(tmp_path / "handbook_cards.csv", check.CARD_COLUMNS, cards),
        _write(tmp_path / "handbook_sources.csv", check.SOURCE_COLUMNS, sources),
        _write(tmp_path / "handbook_left_out.csv", check.LEFT_OUT_COLUMNS, left_out),
    )


def _report(tmp_path: Path, **files):
    return check.check_files(
        *_files(tmp_path, **files), unit_kinds=UNIT_KINDS, topics=TOPICS, max_sentence_chars=MAX_CHARS
    )


def _with(row: tuple, column: str, value: str) -> tuple:
    index = check.CARD_COLUMNS.index(column)
    return row[:index] + (value,) + row[index + 1 :]


def _one_problem(report, fragment: str) -> None:
    assert len(report.problems) == 1, report.problems
    assert fragment in report.problems[0], report.problems


def test_the_made_up_files_pass(tmp_path):
    report = _report(tmp_path)
    assert report.problems == []
    assert (report.cards, report.carded_rules, report.left_out_rules) == (3, 2, 2)
    assert (report.entries, report.rules) == (3, 9)
    assert report.summary().endswith("0 problems")


@pytest.mark.parametrize(
    ("column", "value", "fragment"),
    [
        ("card_id", "AA-1", "not of the shape"),
        ("card_id", "aa-01", "not of the shape"),
        ("unit_kind", "boiler", "unit_kind 'boiler' is not on the closed list"),
        ("topic", "reflux", "topic 'reflux' is not on the closed list"),
        ("quantity", "Made Up", "is not a name"),
        ("quantity", "", "is not a name"),
        ("unit", "", "the unit is blank"),
        ("typical", "two", "is not a number"),
        ("typical", "nan", "is not finite"),
        ("marker", "LIMIT", "the marker must be DEFAULT"),
    ],
)
def test_a_field_of_a_card_is_checked(tmp_path, column, value, fragment):
    cards = [_with(CARDS[0], column, value), *CARDS[1:]]
    _one_problem(_report(tmp_path, cards=cards), fragment)


@pytest.mark.parametrize(
    ("column", "value", "fragment"),
    [
        ("text", "A made-up rule over two lines.", "more than one line"),
        ("text", "A made-up rule\x0bover two lines.", "more than one line"),
        ("text", "A made-up rule\x85over two lines.", "more than one line"),
        ("unit", "deg C", "the unit is blank, of more than one line"),
        ("quantity", "made_up_ratio\n", "is not a name"),
        ("card_id", "AA-01\n", "not of the shape"),
        ("locator", "Table 1.1 rule 2\x1d; PDF p. 10", "one of more than one line"),
    ],
)
def test_a_line_break_of_any_kind_is_refused(tmp_path, column, value, fragment):
    """Any line break that ``str.splitlines`` knows, as K-S1's loader refuses it (K-S1's note,
    Requests to K-S2, item 6)."""
    cards = [_with(CARDS[0], column, value), *CARDS[1:]]
    report = _report(tmp_path, cards=cards)
    assert any(fragment in problem for problem in report.problems), report.problems
    # a field with a line feed spans two lines of the file; the reader names the last
    assert all(problem.startswith(("handbook_cards.csv line 2 ", "handbook_cards.csv line 3 ")) for problem in report.problems), report.problems


def test_a_card_with_the_locator_of_a_left_out_part_is_refused(tmp_path):
    """K-S1's loader drops a card whose source and locator equal a row of rules left out."""
    part = (BOOK, CARDS[1][10], "the printed figure fails a check of its units")
    _one_problem(_report(tmp_path, left_out=[*LEFT_OUT, part]), "the card AA-02 has this source and this locator")


def test_no_more_cards_than_the_loader_takes(tmp_path):
    files = _files(tmp_path)
    report = check.check_files(
        *files, unit_kinds=UNIT_KINDS, topics=TOPICS, max_sentence_chars=MAX_CHARS, max_cards=2
    )
    assert report.problems == ["handbook_cards.csv: 3 cards, more than the 2 that K-S1's loader takes in one file"]
    report = check.check_files(
        *files, unit_kinds=UNIT_KINDS, topics=TOPICS, max_sentence_chars=MAX_CHARS, max_cards=3
    )
    assert report.problems == []


def test_a_card_id_is_used_once(tmp_path):
    cards = [*CARDS, _with(CARDS[2], "locator", "Table 1.11 rule 1 (again); PDF p. 11")]
    _one_problem(_report(tmp_path, cards=cards), "used on line 4 already")


@pytest.mark.parametrize(
    ("text", "fragment"),
    [
        ("", "the text is blank"),
        (" A rule with a space first.", "space at its start or end"),
        ("A rule of two lines.\nThe second line.", "more than one line"),
        ("A rule without a full stop", "must end with a full stop"),
        ("A made-up rule. A second sentence.", "more than one sentence"),
        ("A made-up rule about 1.4). Then more.", "more than one sentence"),
        ("A rule " + "long " * 30 + "end.", "characters (at most 120)"),
        ("A rule after Testbook.", "names the book (Testbook)"),
        ("A rule that Elder gave first.", "names the book (Elder)"),
        ("A rule as in Table 1.11.", "names a table or list of the fixed list (Table 1.11)"),
        ("A rule as in Table 4.2 of some book.", "names a table, a section"),
        ("A rule as in Section 5.4 of some book.", "names a table, a section"),
        ("A rule on PDF p. 10.", "names a page"),
        ("A rule on page 10.", "names a page"),
    ],
)
def test_the_sentence_is_checked(tmp_path, text, fragment):
    cards = [_with(CARDS[0], "text", text), *CARDS[1:]]
    _one_problem(_report(tmp_path, cards=cards), fragment)


def test_decimals_and_brackets_are_one_sentence(tmp_path):
    text = "A made-up drop of 0.69 bar (69 kPa) per made-up unit, and 1.2 to 1.5 times a minimum."
    cards = [_with(CARDS[0], "text", text), *CARDS[1:]]
    assert _report(tmp_path, cards=cards).problems == []


@pytest.mark.parametrize(
    ("low", "high", "typical", "unit", "fragment"),
    [
        ("5", "5", "", "C", "low must be below high"),
        ("6", "5", "", "C", "low must be below high"),
        ("1", "2", "3", "C", "typical must lie between low and high"),
        ("1", "", "0.5", "C", "typical must lie between low and high"),
        ("", "", "", "C", "a card that holds no number must have the unit '-'"),
    ],
)
def test_the_numbers_are_checked(tmp_path, low, high, typical, unit, fragment):
    row = CARDS[1]
    for column, value in (("low", low), ("high", high), ("typical", typical), ("unit", unit)):
        row = _with(row, column, value)
    _one_problem(_report(tmp_path, cards=[CARDS[0], row, CARDS[2]]), fragment)


@pytest.mark.parametrize(
    ("locator", "fragment"),
    [
        ("Table 1.1 rule 2", "must end with '; PDF p. <page>'"),
        ("Table 1.1 rule 2; PDF p. 0", "must end with '; PDF p. <page>'"),
        ("Table 1.1 rule 2; page 10", "must end with '; PDF p. <page>'"),
        ("Table 1.2 rule 1; PDF p. 10", "does not start with a locator_prefix"),
        ("Table 1.1.2 rule 1; PDF p. 10", "does not start with a locator_prefix"),
        ("Table 1.1rule 2; PDF p. 10", "does not start with a locator_prefix"),
        ("Table 1.1 2; PDF p. 10", "does not name the rule's number"),
        ("Table 1.1 rule; PDF p. 10", "does not name the rule's number"),
        ("Table 1.1 rule 2 and more; PDF p. 10", "does not name the rule's number"),
    ],
)
def test_the_locator_names_a_listed_table_the_rule_and_the_page(tmp_path, locator, fragment):
    cards = [_with(CARDS[0], "locator", locator), *CARDS[1:]]
    report = _report(tmp_path, cards=cards)
    assert any(fragment in problem for problem in report.problems), report.problems
    assert report.problems[0].startswith("handbook_cards.csv line 2 (AA-01): ")


def test_a_card_of_another_source_is_not_on_the_list(tmp_path):
    cards = [_with(CARDS[0], "source", "Unlisted (2001) A book"), *CARDS[1:]]
    report = _report(tmp_path, cards=cards)
    assert any("not a source of the fixed list" in problem for problem in report.problems), report.problems


@pytest.mark.parametrize(
    "label",
    ["rule 4a", "rule II.C.1a(3)(a)", "pressure vessels rule 3", "heuristics for ESI above 1.6 rule 2", "note a", "criteria"],
)
def test_the_labels_of_the_counting_rule_are_read(label):
    entries = [check.Entry(2, BOOK, "Table 1.1", 3, 0, 0, "not yet carded")]
    located = check.locate(BOOK, f"Table 1.1 {label} (a remark); PDF p. 10", entries)
    assert isinstance(located, check.Located), located
    assert (located.label, located.page, located.entry.prefix) == (label, 10, "Table 1.1")


def test_the_longest_prefix_wins(tmp_path):
    entries = [
        check.Entry(2, BOOK, "Section 2 list", 3, 0, 0, "not yet carded"),
        check.Entry(3, BOOK, "Section 2 list of rules", 3, 0, 0, "not yet carded"),
    ]
    located = check.locate(BOOK, "Section 2 list of rules rule 3; PDF p. 4", entries)
    assert located.entry.prefix == "Section 2 list of rules" and located.label == "rule 3"


def test_the_cards_of_one_rule_name_one_page(tmp_path):
    cards = [CARDS[0], _with(CARDS[1], "locator", "Table 1.1 rule 2; PDF p. 12"), CARDS[2]]
    _one_problem(_report(tmp_path, cards=cards), "name the pages [10, 12]")


def test_a_rule_left_out_is_checked(tmp_path):
    left_out = [
        LEFT_OUT[0],
        (BOOK, "Table 1.11 rule 2; PDF p. 11", "a reason of my own"),
    ]
    _one_problem(_report(tmp_path, left_out=left_out), "is not of the closed list")


def test_a_rule_is_not_both_carded_and_left_out(tmp_path):
    left_out = [*LEFT_OUT, (BOOK, "Table 1.1 rule 2; PDF p. 10", "the reactor form")]
    sources = [(BOOK, "Table 1.1", "3", "1", "2", "carded whole"), *SOURCES[1:]]
    _one_problem(_report(tmp_path, left_out=left_out, sources=sources), "also holds the cards AA-01, AA-02")


def test_a_rule_is_left_out_once(tmp_path):
    left_out = [*LEFT_OUT, (BOOK, "Table 1.1 note a; PDF p. 10", "not a rule for design")]
    _one_problem(_report(tmp_path, left_out=left_out), "stands on line 2 already")


def test_every_reason_of_the_page_is_taken(tmp_path):
    assert len(check.REASONS) == 8
    assert check.REASONS[-2] == "the printed figure fails a check of its units"
    assert check.REASONS[-1] == "the printed figure contradicts another figure of the same table or list"
    sources = [(BOOK, "Table 1.1", "11", "1", "9", "carded in part"), *SOURCES[1:]]
    left_out = [
        (BOOK, f"Table 1.1 rule {number}; PDF p. 10", reason)
        for number, reason in zip((3, 4, 5, 6, 7, 8, 9, 10), check.REASONS, strict=True)
    ] + [LEFT_OUT[0], LEFT_OUT[1]]
    assert _report(tmp_path, sources=sources, left_out=left_out).problems == []


PART = (BOOK, "Table 1.1 rule 2 (a made-up figure that fails); PDF p. 10", "the printed figure fails a check of its units")


def test_a_part_of_a_carded_rule_is_left_out_beside_its_cards(tmp_path):
    report = _report(tmp_path, left_out=[*LEFT_OUT, PART])
    assert report.problems == []
    assert (report.carded_rules, report.left_out_rules, report.left_out_parts) == (2, 2, 1)
    assert "; 1 parts of carded rules left out;" in report.summary()


def test_a_figure_at_odds_with_another_is_left_out_as_a_part(tmp_path):
    part = (
        BOOK,
        "Table 1.1 rule 2 (a made-up figure at odds with another of its table); PDF p. 10",
        "the printed figure contradicts another figure of the same table or list",
    )
    report = _report(tmp_path, left_out=[*LEFT_OUT, part])
    assert report.problems == []
    assert (report.carded_rules, report.left_out_rules, report.left_out_parts) == (2, 2, 1)


def test_a_part_is_left_out_only_beside_a_card_of_its_rule(tmp_path):
    part = (BOOK, "Table 1.1 rule 3 (a made-up figure that fails); PDF p. 10", PART[2])
    _one_problem(_report(tmp_path, left_out=[*LEFT_OUT, part]), "only beside a card of that rule")


def test_a_part_is_left_out_once(tmp_path):
    _one_problem(_report(tmp_path, left_out=[*LEFT_OUT, PART, PART]), "the part stands on line 4 already")


def test_a_rule_is_not_left_out_whole_and_in_part(tmp_path):
    whole = (BOOK, "Table 1.1 rule 2; PDF p. 10", "not a rule for design")
    sources = [(BOOK, "Table 1.1", "3", "1", "2", "carded whole"), *SOURCES[1:]]
    report = _report(tmp_path, left_out=[*LEFT_OUT, PART, whole], sources=sources)
    assert len(report.problems) == 2, report.problems
    assert any("also holds the cards AA-01, AA-02" in problem for problem in report.problems)
    assert any("left out whole on line 5, and a part of it here" in problem for problem in report.problems)


@pytest.mark.parametrize(
    ("row", "fragment"),
    [
        ((BOOK, "Table 1.1", "3", "2", "1", "carded whole"), "the files give cards 1 and left_out 1"),
        ((BOOK, "Table 1.1", "3", "1", "1", "carded whole"), "the note must be 'carded in part'"),
        ((BOOK, "Table 1.1", "2", "1", "1", "carded in part"), "the note must be 'carded whole'"),
        ((BOOK, "Table 1.1", "1", "1", "1", "carded whole"), "is more than rules_in_the_book"),
        ((BOOK, "Table 1.1", "three", "1", "1", "carded in part"), "must be whole numbers"),
    ],
)
def test_the_counts_of_the_fixed_list_are_checked(tmp_path, row, fragment):
    report = _report(tmp_path, sources=[row, *SOURCES[1:]])
    assert any(fragment in problem for problem in report.problems), report.problems


def test_a_table_not_yet_carded_says_so(tmp_path):
    sources = [*SOURCES[:2], (OTHER, "List of rules", "4", "0", "0", "carded in part")]
    _one_problem(_report(tmp_path, sources=sources), "the note must be 'not yet carded'")


def test_an_entry_stands_once_and_covers_no_other(tmp_path):
    sources = [*SOURCES, (BOOK, "Table 2", "1", "0", "0", "not yet carded"), (BOOK, "Table 2(a)", "1", "0", "0", "not yet carded")]
    _one_problem(_report(tmp_path, sources=sources), "the prefix 'Table 2' of line 5 covers 'Table 2(a)'")
    sources = [*SOURCES, SOURCES[2]]
    _one_problem(_report(tmp_path, sources=sources), "stands twice")


def test_a_note_may_end_with_one_remark(tmp_path):
    """Amendment 127: an entry whose count is not yet recounted at the book says so in its note."""
    remark = "not yet carded; the count is to be recounted at the book"
    sources = [*SOURCES[:2], (OTHER, "List of rules", "4", "0", "0", remark)]
    assert _report(tmp_path, sources=sources).problems == []
    for note in ("not yet carded; ", "carded whole; a remark", "not yet carded;a remark"):
        sources = [*SOURCES[:2], (OTHER, "List of rules", "4", "0", "0", note)]
        _one_problem(_report(tmp_path, sources=sources), "the note must be 'not yet carded'")


def test_one_book_under_two_source_strings_is_one_book(tmp_path):
    """A book stands plain and with "(adapted from ...)" at the end; an entry or a prefix that
    covers another is checked across both strings (the advising session's readers, k2_cards-5)."""
    adapted = BOOK + " (adapted from Elder 1990)"
    sources = [*SOURCES, (adapted, "Table 1.11", "2", "0", "0", "not yet carded")]
    _one_problem(_report(tmp_path, sources=sources), "'Table 1.11' of this book stands twice")
    sources = [*SOURCES, (adapted, "Table 1.1(a)", "2", "0", "0", "not yet carded")]
    _one_problem(_report(tmp_path, sources=sources), "line 5: the prefix 'Table 1.1' of line 2 covers 'Table 1.1(a)'")
    sources = [*SOURCES, (adapted, "Table 1.2", "2", "0", "0", "not yet carded")]
    assert _report(tmp_path, sources=sources).problems == []


def test_the_command_leaves_sys_path_as_it_was(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(sys, "path", [p for p in sys.path if Path(p or ".").resolve() != ROOT])
    before = list(sys.path)
    cards, sources, left_out = _files(tmp_path)
    check.main(["--cards", str(cards), "--sources", str(sources), "--left-out", str(left_out)])
    capsys.readouterr()
    assert sys.path == before


def test_a_card_file_with_no_card_is_refused(tmp_path):
    """K-S1's loader refuses a card file with a header and no rows as a whole, so the checker does too."""
    sources = [row[:3] + ("0", "0", check.NOTE_NONE) for row in SOURCES]
    _one_problem(_report(tmp_path, cards=[], sources=sources, left_out=[]), "no card in the file")


def test_a_file_with_other_columns_or_none_is_refused(tmp_path):
    cards, sources, left_out = _files(tmp_path)
    cards.write_text("row_id,unit_kind,slot\n", encoding="utf-8")
    report = check.check_files(cards, sources, left_out, unit_kinds=UNIT_KINDS, topics=TOPICS, max_sentence_chars=MAX_CHARS)
    assert report.problems == ["handbook_cards.csv: the columns must be " + ", ".join(check.CARD_COLUMNS)]
    left_out.unlink()
    report = check.check_files(cards, sources, left_out, unit_kinds=UNIT_KINDS, topics=TOPICS, max_sentence_chars=MAX_CHARS)
    assert "handbook_left_out.csv: missing" in report.problems


def test_the_command_refuses_without_k_s1s_module(tmp_path, monkeypatch, capsys):
    # An earlier test of the same run may have imported K-S1's module, which leaves the attribute
    # ``handbook`` on the package; ``from sketch2sim.optim.agents import handbook`` reads that
    # attribute before ``sys.modules`` (amendment 126, 126.8, item 3 (a)). monkeypatch puts the
    # attribute and the entry back after the test.
    import sketch2sim.optim.agents as agents_package

    monkeypatch.delattr(agents_package, "handbook", raising=False)
    monkeypatch.setitem(sys.modules, "sketch2sim.optim.agents.handbook", None)
    cards, sources, left_out = _files(tmp_path)
    code = check.main(["--cards", str(cards), "--sources", str(sources), "--left-out", str(left_out)])
    assert code == 2
    assert "refused: the closed lists come from sketch2sim/optim/agents/handbook.py" in capsys.readouterr().err


def test_the_command_takes_k_s1s_lists(tmp_path, capsys):
    if not HANDBOOK_PY.exists():
        pytest.skip("K-S1's handbook.py is not in this tree")
    import sketch2sim.optim.agents.handbook as handbook

    assert {"column", "heater", "any"} <= set(handbook.UNIT_KINDS)
    assert {"stage_count", "outlet_temperature", "general"} <= set(handbook.TOPICS)
    cards, sources, left_out = _files(tmp_path)
    code = check.main(["--cards", str(cards), "--sources", str(sources), "--left-out", str(left_out)])
    out = capsys.readouterr().out
    assert code == 0, out
    assert out.strip().endswith("0 problems")


def test_the_trees_card_files_pass(capsys):
    """The tree's own three files with K-S1's lists (a build that holds both heads)."""
    if not HANDBOOK_PY.exists():
        pytest.skip("K-S1's handbook.py is not in this tree")
    import sketch2sim.optim.agents.handbook as handbook  # a broken module fails here, not as a skip

    # the lists come from this tree's module, not from another checkout's package (f_lists-4)
    assert Path(handbook.__file__).resolve() == HANDBOOK_PY.resolve()
    code = check.main([])
    out = capsys.readouterr().out
    assert code == 0, out
