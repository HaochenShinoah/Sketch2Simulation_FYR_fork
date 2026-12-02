"""H1: the case-free extract of the verified call list (``spec_loop/verified_calls.py``).

The extract holds one row for each distinct (object kind, member, access, status) of the
registry's entries and nothing else of an entry. The guard list below names the
development case (its name, unit tags, component names and run ids: the four classes of
B-S1's task 5 (j) check); a test may name it (RULES.md section 3, rule 22). No test starts
HYSYS, and no test writes the shipped file.
"""

from __future__ import annotations

import csv
import io
import re
from pathlib import Path

import pytest

from sketch2sim.optim.hysys.com_facts import Member, Registry, load_registry
from sketch2sim.optim.spec_loop import verified_calls as vc

ROOT = Path(__file__).resolve().parents[2]
AUDIT_TOKENS = ROOT / "tools" / "paper" / "no_cs4_tokens.txt"

# The guard list of task 5 (j): the case's name, its unit tags, its run ids (matched at a
# boundary, without regard to case), and its component names (matched anywhere, without
# regard to case, so that a member such as "<Component>Value" is caught too).
CASE_NAMES = ("cs4", "HDA", "probe11", "probe16")
UNIT_TAGS = tuple(
    f"{tag}{sep}{number}"
    for tag, numbers in (
        ("C", ("101",)),
        ("E", ("101", "102", "103", "104", "105", "106")),
        ("H", ("101",)),
        ("P", ("101", "102")),
        ("R", ("101",)),
        ("T", ("101",)),
        ("V", ("101", "102", "103", "104")),
        ("RCY", ("1", "2", "3")),
    )
    for number in numbers
    for sep in ("-", "")
)
RUN_IDS = ("run 6", "run6", "m1_cs4", "20261130T202437Z-d2037d")
WORDS = (
    "hydrodealkylation",
    "oracle",
    "hydrogen",
    "methane",
    "benzene",
    "toluene",
    "diphenyl",
    "biphenyl",
)


def _bounded(token: str) -> re.Pattern[str]:
    """A token at a boundary: no letter or digit beside a letter at its ends, no digit
    beside a digit (the audit's rule, so that a tag with a suffix letter still matches)."""
    head = token[0]
    tail = token[-1]
    before = (
        r"(?<![A-Za-z0-9])" if head.isalpha() else r"(?<!\d)" if head.isdigit() else ""
    )
    after = (
        r"(?![A-Za-z0-9])" if tail.isalpha() else r"(?!\d)" if tail.isdigit() else ""
    )
    return re.compile(before + re.escape(token) + after, re.IGNORECASE)


def _case_hits(text: str) -> list[str]:
    hits = [t for t in (*CASE_NAMES, *UNIT_TAGS, *RUN_IDS) if _bounded(t).search(text)]
    low = text.lower()
    return hits + [w for w in WORDS if w in low]


def _entry(
    object_kind: str,
    member: str,
    access: str,
    status: str,
    *,
    id: str,
    condition: str = "",
    result: str = "a result",
    probes: tuple[str, ...] = ("P1",),
    sections: tuple[int, ...] = (1,),
) -> Member:
    return Member(
        id=id,
        object=object_kind,
        member=member,
        access=access,
        status=status,
        condition=condition,
        result=result,
        probes=probes,
        sections=sections,
    )


def _registry(*members: Member) -> Registry:
    return Registry(hysys="a stand-in version", members=members)


def test_the_shipped_csv_is_current():
    """The committed file equals the rendering of the shipped registry."""
    assert vc.PATH == Path(vc.__file__).with_name("verified_calls.csv")
    assert vc.PATH.is_file()
    assert vc.check() == []
    assert vc.PATH.read_bytes().decode("utf-8") == vc.render(vc.rows())


def test_one_row_per_distinct_entry_of_the_shipped_registry():
    registry = load_registry()
    distinct = {(m.object, m.member, m.access, m.status) for m in registry.members}
    assert vc.rows() == vc.rows(registry) == sorted(distinct)
    assert len(vc.rows()) == len(distinct)


def test_the_rows_hold_nothing_else_of_an_entry():
    """A stand-in registry's ids, conditions, results, probes and sections appear nowhere
    in the rows or in their text."""
    registry = _registry(
        _entry(
            "kind_a",
            "MemberOne",
            "get",
            "verified",
            id="ID-MARK-ALPHA",
            condition="CONDITION-MARK-BETA",
            result="RESULT-MARK-GAMMA",
            probes=("P97", "R6"),
            sections=(58,),
        ),
        _entry(
            "kind_b",
            "Member.Two",
            "put",
            "negative",
            id="ID-MARK-DELTA",
            condition="CONDITION-MARK-EPSILON",
            result="RESULT-MARK-ZETA",
            probes=("E1",),
            sections=(59,),
        ),
    )
    rows = vc.rows(registry)
    assert rows == [
        ("kind_a", "MemberOne", "get", "verified"),
        ("kind_b", "Member.Two", "put", "negative"),
    ]
    text = vc.render(rows)
    for mark in (
        "ID-MARK",
        "CONDITION-MARK",
        "RESULT-MARK",
        "P97",
        "R6",
        "E1",
        "58",
        "59",
    ):
        assert mark not in text
        assert all(mark not in field for row in rows for field in row)


def test_two_statuses_of_one_member_give_two_rows_and_one_status_one_row():
    registry = _registry(
        _entry("kind", "Twice", "get", "verified", id="a", condition="when held"),
        _entry("kind", "Twice", "get", "negative", id="b", condition="when free"),
        _entry("kind", "Once", "put", "verified", id="c", condition="when held"),
        _entry("kind", "Once", "put", "verified", id="d", condition="when free"),
    )
    assert vc.rows(registry) == [
        ("kind", "Once", "put", "verified"),
        ("kind", "Twice", "get", "negative"),
        ("kind", "Twice", "get", "verified"),
    ]


def test_the_rows_are_sorted():
    registry = _registry(
        _entry("zeta", "B", "put", "tlb", id="1"),
        _entry("alpha", "B", "get", "verified", id="2"),
        _entry("alpha", "A", "put", "negative", id="3"),
        _entry("alpha", "A", "call", "verified", id="4"),
    )
    rows = vc.rows(registry)
    assert rows == sorted(rows)
    assert rows[0] == ("alpha", "A", "call", "verified")
    assert rows[-1] == ("zeta", "B", "put", "tlb")


def test_render_is_csv_with_the_header_first_and_lf_line_ends():
    rows = [
        ("kind", "Plain.Member", "get", "verified"),
        ("kind", 'Item("a, b")', "call", "tlb"),
        ("kind", "Wert\u00e4", "put", "negative"),
    ]
    text = vc.render(rows)
    assert vc.COLUMNS == ("object_kind", "member", "access", "status")
    assert text.split("\n", 1)[0] == ",".join(vc.COLUMNS)
    assert "\r" not in text and text.endswith("\n") and not text.endswith("\n\n")
    assert text.encode("utf-8").decode("utf-8") == text
    parsed = list(csv.reader(io.StringIO(text, newline="")))
    assert parsed[0] == list(vc.COLUMNS)
    assert [tuple(r) for r in parsed[1:]] == rows
    assert vc.render([]) == ",".join(vc.COLUMNS) + "\n"


def test_check_names_each_difference(tmp_path):
    registry = _registry(
        _entry("kind", "Kept", "get", "verified", id="a"),
        _entry("kind", "Lost", "get", "verified", id="b"),
    )
    path = tmp_path / "extract.csv"
    assert any("missing" in d for d in vc.check(path, registry))
    good = vc.render(vc.rows(registry))
    path.write_bytes(good.encode("utf-8"))
    assert vc.check(path, registry) == []
    stale = good.replace("kind,Lost,get,verified\n", "kind,Extra,put,tlb\n")
    path.write_bytes(stale.encode("utf-8"))
    differences = vc.check(path, registry)
    assert any("kind,Lost,get,verified" in d for d in differences)
    assert any("kind,Extra,put,tlb" in d for d in differences)
    path.write_bytes(good.replace("\n", "\r\n").encode("utf-8"))
    assert any("line end" in d for d in vc.check(path, registry))
    lines = good.splitlines(keepends=True)
    path.write_bytes("".join([lines[0], lines[2], lines[1]]).encode("utf-8"))
    assert vc.check(path, registry) != []
    path.write_bytes(good.rstrip("\n").encode("utf-8"))
    assert vc.check(path, registry) != []
    path.write_bytes(b"\xff\xfe" + good.encode("utf-16-le"))
    assert vc.check(path, registry) != []


def test_the_command_writes_and_checks(tmp_path, capsys):
    path = tmp_path / "extract.csv"
    assert vc.main(["check"]) == 0
    assert vc.main(["check", "--path", str(path)]) == 1
    assert "missing" in capsys.readouterr().out
    path.write_bytes(b"object_kind,member,access,status\nkind,Gone,get,verified\n")
    assert vc.main(["check", "--path", str(path)]) == 1
    assert "kind,Gone,get,verified" in capsys.readouterr().out
    assert vc.main(["write", "--path", str(path)]) == 0
    assert path.read_bytes() == vc.render(vc.rows()).encode("utf-8")
    assert vc.main(["check", "--path", str(path)]) == 0
    assert vc.main(["write", "--path", str(path)]) == 0
    assert "unchanged" in capsys.readouterr().out


def test_the_extract_names_no_case_thing():
    """No name of the guard list stands in the shipped file, and no number stands alone
    in it (a digit only inside a member's name)."""
    text = vc.PATH.read_bytes().decode("utf-8")
    assert _case_hits(text) == []
    assert not re.search(r"(?<![A-Za-z0-9_.])\d", text)
    # the guard itself finds what it looks for
    assert _case_hits("kind,BenzenePurity,get,verified\nkind,T-101A.Duty,get,tlb") == [
        "T-101",
        "benzene",
    ]


def test_no_token_of_the_audit_list_when_the_tree_has_it():
    """On a tree that holds P-S1's token list (the integration branch), none of its
    name, path, hash-only or species tokens stands in the extract (the audit's rule)."""
    if not AUDIT_TOKENS.is_file():
        pytest.skip("tools/paper/no_cs4_tokens.txt is not in this tree")
    tokens = []
    for line in AUDIT_TOKENS.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith(("#", "[")):
            continue
        kind, _, token = line.partition(" ")
        if kind in ("name", "path", "hash-only", "species") and token.strip():
            tokens.append(token.strip().replace("\\", "/"))
    assert tokens
    text = vc.PATH.read_bytes().decode("utf-8")
    assert [t for t in tokens if _bounded(t).search(text)] == []
