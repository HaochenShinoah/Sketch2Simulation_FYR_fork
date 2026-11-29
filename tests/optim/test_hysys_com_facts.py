"""The registry of COM members (hysys_com_facts.json) and its rendering into the facts file."""

from __future__ import annotations

import copy
import json
import re

import pytest

from sketch2sim.optim.hysys import com_facts as cf


def entry(**overrides):
    base = {
        "id": "pfr.TubeLengthValue.put",
        "object": "pfr",
        "member": "TubeLengthValue",
        "access": "put",
        "status": "verified",
        "condition": "with the solver held",
        "result": "the volume written through the length re-solves on release",
        "probes": ["P10"],
        "sections": [12],
    }
    base.update(overrides)
    return base


SYNTHETIC = {
    "hysys": "Aspen HYSYS V11 (build 110395)",
    "members": [
        entry(),
        entry(
            id="pfr.TotalVolume.put",
            member="TotalVolume",
            status="negative",
            result="raises E_ACCESSDENIED while length and diameter are specified",
        ),
        entry(
            id="tray_section.NumberOfTrays.put",
            object="tray_section",
            member="NumberOfTrays",
            condition="with the solver running",
            result="42 reads back 42",
            probes=["P11", "P13"],
            sections=[13, 16],
        ),
        entry(
            id="tray_section.NumberOfTrays.put.2",
            object="tray_section",
            member="NumberOfTrays",
            status="negative",
            condition="under the hold",
            result="accepted, reads back 10 | ignored",
            probes=["P11"],
            sections=[13],
        ),
        entry(
            id="solver.Mode.get",
            object="solver",
            member="Mode",
            access="get",
            status="tlb",
            condition="",
            result="0 steady state, 1 dynamic",
            probes=["TLB"],
            sections=[2],
        ),
    ],
}


def load(tmp_path, data, name="hysys_com_facts.json"):
    path = tmp_path / name
    path.write_text(json.dumps(data), encoding="utf-8")
    return cf.load_registry(path)


@pytest.fixture
def registry(tmp_path):
    return load(tmp_path, SYNTHETIC)


def test_the_registry_answers_what_is_verified(registry):
    assert registry.is_verified("pfr", "TubeLengthValue", "put")
    assert not registry.is_verified("pfr", "TotalVolume", "put")
    assert not registry.is_verified("solver", "Mode", "get")
    assert registry.is_verified("tray_section", "NumberOfTrays", "put")
    (verified,) = registry.require_verified("tray_section", "NumberOfTrays", "put")
    assert verified.condition == "with the solver running"
    with pytest.raises(cf.UnverifiedMember, match="negative: raises E_ACCESSDENIED"):
        registry.require_verified("pfr", "TotalVolume", "put")
    with pytest.raises(cf.UnverifiedMember, match="not recorded"):
        registry.require_verified("pfr", "VolumeValue", "put")


def test_a_validator_gets_one_line_per_unverified_use(registry):
    problems = registry.check(
        [
            ("pfr", "TubeLengthValue", "put"),
            ("pfr", "TotalVolume", "put"),
            ("solver", "Mode", "get"),
        ]
    )
    assert len(problems) == 2
    assert problems[0].startswith("pfr.TotalVolume (put) is not verified")
    assert "tlb" in problems[1]


# One member under two accesses of different status, each way round, and a member
# recorded under one access only: what is verified is a member with its access, so a
# verified put does not cover the get (the session does not read Solver.CanSolve back).
TWO_ACCESSES = {
    "hysys": "Aspen HYSYS V11 (build 110395)",
    "members": [
        entry(),  # pfr.TubeLengthValue: put only
        entry(
            id="solver.CanSolve.put",
            object="solver",
            member="CanSolve",
            condition="",
            result="holds and releases the solver",
            probes=["P1", "P2"],
            sections=[2],
        ),
        entry(
            id="solver.CanSolve.get",
            object="solver",
            member="CanSolve",
            access="get",
            status="tlb",
            condition="",
            result="the hold state",
            probes=["TLB"],
            sections=[2],
        ),
        entry(
            id="pfr.TotalVolumeValue.get",
            member="TotalVolumeValue",
            access="get",
            result="reads the volume back",
        ),
        entry(
            id="pfr.TotalVolumeValue.put",
            member="TotalVolumeValue",
            status="negative",
            result="raises E_ACCESSDENIED under the hold",
        ),
    ],
}


def test_the_access_is_part_of_what_is_verified(tmp_path):
    registry = load(tmp_path, TWO_ACCESSES)
    assert [m.access for m in registry.find("solver", "CanSolve")] == ["put", "get"]
    assert [m.id for m in registry.find("solver", "CanSolve", "get")] == [
        "solver.CanSolve.get"
    ]
    assert registry.find("pfr", "TubeLengthValue", "get") == []
    assert registry.is_verified("solver", "CanSolve", "put")
    assert not registry.is_verified("solver", "CanSolve", "get")
    assert registry.is_verified("pfr", "TotalVolumeValue", "get")
    assert not registry.is_verified("pfr", "TotalVolumeValue", "put")
    (verified,) = registry.require_verified("solver", "CanSolve", "put")
    assert verified.access == "put"
    with pytest.raises(cf.UnverifiedMember, match=r"\(get\) is not verified: tlb"):
        registry.require_verified("solver", "CanSolve", "get")
    assert registry.check(
        [
            ("solver", "CanSolve", "put"),
            ("solver", "CanSolve", "get"),
            ("pfr", "TotalVolumeValue", "get"),
            ("pfr", "TotalVolumeValue", "put"),
            ("pfr", "TubeLengthValue", "put"),
            ("pfr", "TubeLengthValue", "get"),
        ]
    ) == [
        "solver.CanSolve (get) is not verified: tlb: the hold state",
        "pfr.TotalVolumeValue (put) is not verified: negative: "
        "raises E_ACCESSDENIED under the hold",
        "pfr.TubeLengthValue (get) is not verified: not recorded",
    ]


@pytest.mark.parametrize(
    ("mutate", "message"),
    [
        # the document
        (lambda d: d.pop("hysys"), "exactly the keys"),
        (lambda d: d.update(notes="x"), "exactly the keys 'hysys' and 'members'"),
        (lambda d: d.update(hysys=""), "'hysys' names the HYSYS version"),
        (lambda d: d.update(hysys=11), "'hysys' names the HYSYS version"),
        (lambda d: d.update(members=[]), "'members' is a non-empty list"),
        (lambda d: d.update(members=entry()), "'members' is a non-empty list"),
        # the keys of an entry
        (lambda d: d["members"][0].pop("condition"), "exactly the keys"),
        (lambda d: d["members"][0].update(note="x"), "exactly the keys"),
        (  # the key names in a list, not an entry
            lambda d: d["members"].append(sorted(entry())),
            r"members\[5\]: an entry has exactly the keys",
        ),
        # the strings
        (lambda d: d["members"][0].update(id=""), "id is a non-empty string"),
        (lambda d: d["members"][0].update(id=["pfr"]), "id is a non-empty string"),
        (lambda d: d["members"][0].update(object=""), "object is a non-empty string"),
        (lambda d: d["members"][0].update(member=" "), "member is a non-empty string"),
        (lambda d: d["members"][0].update(member=7), "member is a non-empty string"),
        (lambda d: d["members"][0].update(result=" "), "result is a non-empty string"),
        (lambda d: d["members"][0].update(id={"pfr": 1}), "id is a non-empty string"),
        (lambda d: d["members"][0].update(condition=None), "condition is a string"),
        # the access and the status
        (lambda d: d["members"][0].update(access="set"), "access is one of"),
        (lambda d: d["members"][0].update(status="maybe"), "status is one of"),
        # the probes
        (lambda d: d["members"][0].update(probes=[]), "probes is a non-empty list"),
        (lambda d: d["members"][0].update(probes="P10"), "probes is a non-empty list"),
        (lambda d: d["members"][0].update(probes=[10]), "probes is a non-empty list"),
        (
            lambda d: d["members"][0].update(probes=["P0"]),
            "probes is a non-empty list",
        ),
        (
            lambda d: d["members"][0].update(probes=["P20"]),
            "probes is a non-empty list",
        ),
        (
            lambda d: d["members"][0].update(probes=["P99"]),
            "probes is a non-empty list",
        ),
        (  # a trailing line end would split the rendered row
            lambda d: d["members"][0].update(probes=["P1\n"]),
            "probes is a non-empty list",
        ),
        (lambda d: d["members"][4].update(probes=["P2"]), "cites the type library"),
        # the sections
        (lambda d: d["members"][0].update(sections=[]), "sections is a non-empty list"),
        (lambda d: d["members"][0].update(sections=12), "sections is a non-empty list"),
        (
            lambda d: d["members"][0].update(sections=["12"]),
            "sections is a non-empty list",
        ),
        (
            lambda d: d["members"][0].update(sections=[True]),
            "sections is a non-empty list",
        ),
        (
            lambda d: d["members"][0].update(sections=[0]),
            "sections is a non-empty list",
        ),
        (
            lambda d: d["members"][0].update(sections=[31]),
            "sections is a non-empty list",
        ),
        # the ids
        (
            lambda d: d["members"][1].update(id="pfr.TubeLengthValue.put"),
            "duplicate id",
        ),
    ],
)
def test_a_broken_registry_is_refused(tmp_path, mutate, message):
    data = copy.deepcopy(SYNTHETIC)
    mutate(data)
    path = tmp_path / "bad.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(cf.RegistryError, match=message):
        cf.load_registry(path)


@pytest.mark.parametrize("document", [[SYNTHETIC], None, "registry"])
def test_a_registry_that_is_not_an_object_is_refused(tmp_path, document):
    with pytest.raises(cf.RegistryError, match="an object with exactly the keys"):
        load(tmp_path, document)


def test_every_problem_of_a_registry_is_listed(tmp_path):
    data = copy.deepcopy(SYNTHETIC)
    data["members"][0].update(status="maybe")
    data["members"][2].update(sections=[])
    with pytest.raises(cf.RegistryError) as refused:
        load(tmp_path, data)
    assert str(refused.value).splitlines() == [
        "members[0] ('pfr.TubeLengthValue.put'): "
        "status is one of ('verified', 'negative', 'tlb')",
        "members[2] ('tray_section.NumberOfTrays.put'): "
        "sections is a non-empty list of section numbers",
    ]


def test_the_rendering_has_one_table_per_object_kind(registry):
    text = cf.render_markdown(registry)
    assert text.startswith(cf.BEGIN) and text.endswith(cf.END)
    assert (
        "5 entries on Aspen HYSYS V11 (build 110395): 2 verified, 2 negative, 1 from"
        in text
    )
    assert [line for line in text.splitlines() if line.startswith("**")] == [
        "**pfr**",
        "**solver**",
        "**tray_section**",
    ]
    assert r"accepted, reads back 10 \| ignored" in text  # a | in a cell is escaped
    assert cf.render_markdown(registry) == text  # deterministic


# A | in a condition and in a member, and a line end (LF, CRLF or a lone CR) in a result
# or a condition: each stays in its cell, and each row stays one line of 7 cells.
CELLS = {
    "hysys": "Aspen HYSYS V11 (build 110395)",
    "members": [
        entry(id="pipe.condition", condition="held | released", result="reads back"),
        entry(id="pipe.member", member="Item|Value", result="reads back"),
        entry(id="lf.result", member="Lf", result="line one\nline two"),
        entry(id="crlf.result", member="CrLf", result="line one\r\nline two"),
        entry(
            id="cr.condition",
            member="Cr",
            condition="held\rreleased",
            result="x | y\n| z",
        ),
    ],
}
UNESCAPED_PIPE = re.compile(r"(?<!\\)\|")


def test_every_cell_escapes_a_pipe_and_folds_a_line_end(tmp_path):
    text = cf.render_markdown(load(tmp_path, CELLS))
    assert "\r" not in text
    table = [line for line in text.splitlines() if line.startswith("|")]
    assert len(table) == 2 + len(CELLS["members"])  # header, delimiter, one row each
    assert table[2:] == [
        r"| `Cr` | put | verified | held released | x \| y \| z | P10 | 12 |",
        "| `CrLf` | put | verified | with the solver held | line one line two | P10 | 12 |",
        r"| `Item\|Value` | put | verified | with the solver held | reads back | P10 | 12 |",
        "| `Lf` | put | verified | with the solver held | line one line two | P10 | 12 |",
        r"| `TubeLengthValue` | put | verified | held \| released | reads back | P10 | 12 |",
    ]
    for line in table:
        assert len(UNESCAPED_PIPE.findall(line)) == 8, line


@pytest.mark.parametrize("eol", ["\n", "\r\n"])
def test_a_line_end_in_a_cell_reads_back_as_rendered(tmp_path, eol):
    # what render writes is what render --check reads back (with universal newlines): a
    # CR left in a cell would make --check call stale a block that render leaves alone
    registry = load(tmp_path, CELLS)
    facts = tmp_path / "facts.md"
    facts.write_bytes(f"# facts{eol}{eol}{cf.BEGIN}{eol}old{eol}{cf.END}{eol}".encode())
    assert cf.write_into_facts_file(registry, facts) is True
    block = cf.rendered_block(facts.read_text(encoding="utf-8"))
    assert block == cf.render_markdown(registry)
    assert cf.write_into_facts_file(registry, facts) is False


def test_the_rendering_replaces_the_block_of_the_facts_file_and_keeps_its_line_ends(
    tmp_path, registry
):
    facts = tmp_path / "facts.md"
    facts.write_bytes(
        f"# facts\r\n\r\nintro\r\n\r\n{cf.BEGIN}\r\nold\r\n{cf.END}\r\n\r\nafter\r\n".encode()
    )
    assert cf.write_into_facts_file(registry, facts) is True
    raw = facts.read_bytes().decode()
    assert "\n" not in raw.replace("\r\n", "")  # CRLF kept everywhere
    assert cf.rendered_block(raw) == cf.render_markdown(registry)
    assert raw.startswith("# facts\r\n") and raw.endswith("after\r\n")
    assert cf.write_into_facts_file(registry, facts) is False  # already current


def test_a_facts_file_without_the_block_is_refused(tmp_path, registry):
    facts = tmp_path / "facts.md"
    facts.write_text("# facts\n", encoding="utf-8")
    with pytest.raises(cf.RegistryError, match="no generated block"):
        cf.write_into_facts_file(registry, facts)


def test_a_block_without_its_end_marker_is_refused(tmp_path, registry):
    # BEGIN lies far enough into the file that, were the missing END taken as index -1,
    # the block's slice would come out empty and the write would prepend a second block
    original = (
        "# facts\n\n" + "intro\n" * 20 + f"\n{cf.BEGIN}\nold\n\nafter\n"
    ).encode()
    facts = tmp_path / "facts.md"
    facts.write_bytes(original)
    assert cf.rendered_block(original.decode()) is None
    with pytest.raises(cf.RegistryError, match="no generated block"):
        cf.write_into_facts_file(registry, facts)
    assert facts.read_bytes() == original  # left alone


def test_an_end_marker_quoted_before_the_block_does_not_hide_it(tmp_path, registry):
    prose = f"# facts\n\nThe block ends at {cf.END}.\n\n"
    # an END before BEGIN is not the end of the block
    assert cf.rendered_block(f"{prose}{cf.BEGIN}\nold\n") is None
    facts = tmp_path / "facts.md"
    facts.write_bytes(f"{prose}{cf.BEGIN}\nold\n{cf.END}\n\nafter\n".encode())
    assert cf.rendered_block(facts.read_text(encoding="utf-8")) == (
        f"{cf.BEGIN}\nold\n{cf.END}"
    )
    assert cf.write_into_facts_file(registry, facts) is True
    raw = facts.read_bytes().decode()
    assert raw.startswith(prose) and raw.endswith(f"{cf.END}\n\nafter\n")
    assert cf.rendered_block(raw) == cf.render_markdown(registry)


def test_the_token_of_run_2_is_accepted_and_no_other_run(tmp_path):
    # R2: run 2 of M1_RUN_PLAN.md (D0 on the cs4 build); Haochen approved the token on 2026-11-28
    data = copy.deepcopy(SYNTHETIC)
    data["members"][0].update(probes=["P11", "R2"])
    assert load(tmp_path, data).members[0].probes == ("P11", "R2")
    for token in ("R1", "R3", "R20", "r2", "R2 "):
        data["members"][0].update(probes=[token])
        path = tmp_path / "bad.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        with pytest.raises(cf.RegistryError, match="P1 ... P19, R2 or TLB"):
            cf.load_registry(path)


# --------------------------------------------------------------------------- the shipped registry
@pytest.fixture(scope="module")
def shipped():
    return cf.load_registry()


def test_the_shipped_registry_loads_and_names_its_version(shipped):
    assert shipped.hysys == "Aspen HYSYS V11 (build 110395)"
    statuses = {m.status for m in shipped.members}
    assert statuses == {"verified", "negative", "tlb"}
    # the facts file has sections 1 to 24 (18: probe 14; 19: probe 15; 20: probe 17; 21: probe 18; 22: probe 19;
    # 23: run 2, D0 on the cs4 build; 24: probe 16, the acceptance oracle)
    assert all(1 <= s <= 24 for m in shipped.members for s in m.sections)


# The COM members HysysSession uses (sketch2sim/optim/hysys/session.py): each must be
# verified, and the session must not depend on reading CanSolve back.
SESSION_USES = [
    ("application", "Visible", "put"),
    ("application", "SimulationCases.Open", "call"),
    ("application", "Quit", "call"),
    ("simulation_case", "Activate", "call"),
    ("simulation_case", "SaveAs", "call"),
    ("simulation_case", "Close", "call"),
    ("solver", "CanSolve", "put"),
]


def test_every_member_the_session_uses_is_verified(shipped):
    assert shipped.check(SESSION_USES) == []
    assert not shipped.is_verified("solver", "CanSolve", "get")
    # the save the session makes is the verified one: with the solver free
    conditions = {
        m.condition: m.status for m in shipped.find("simulation_case", "SaveAs", "call")
    }
    assert conditions["with the solver free"] == "verified"
    assert "negative" in conditions.values()  # held after structural changes (probe 11)


def test_the_registry_holds_the_facts_the_plan_rests_on(shipped):
    # A2: the reactor volume is written through the tube length (probe 10)
    assert shipped.is_verified("pfr", "TubeLengthValue", "put")
    # W2 / probe 13: the segment count is writable with the solver running
    assert shipped.is_verified("pfr", "NumberOfSegments", "put")
    # W16.6: a stage count written under the hold is ignored (probe 11)
    by_status = {m.status for m in shipped.find("tray_section", "NumberOfTrays", "put")}
    assert by_status == {"verified", "negative"}
    (held,) = [
        m
        for m in shipped.find("tray_section", "NumberOfTrays", "put")
        if m.status == "negative"
    ]
    assert "hold" in held.condition


def test_the_facts_file_holds_the_rendered_registry(shipped):
    text = cf.FACTS_PATH.read_text(encoding="utf-8")
    assert cf.rendered_block(text) == cf.render_markdown(shipped)


# The command, on a copy of the facts file with either line end and the shipped registry:
# --check finds the copy current, then stale after a hand edit inside the block, and
# writes nothing; render restores the copy byte for byte; both then agree it is current.
@pytest.mark.parametrize("eol", [b"\n", b"\r\n"])
def test_render_and_render_check_on_a_copy_of_the_facts_file(tmp_path, capsys, eol):
    original = cf.FACTS_PATH.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", eol)
    facts = tmp_path / cf.FACTS_PATH.name
    facts.write_bytes(original)
    render = ["render", "--facts", str(facts)]

    assert cf.main([*render, "--check"]) == 0
    assert capsys.readouterr().out == "current\n"

    end = cf.END.encode()
    edited = original.replace(end, b"a hand edit" + eol + end, 1)
    facts.write_bytes(edited)
    assert cf.main([*render, "--check"]) == 1
    assert capsys.readouterr().out == "stale: run render\n"
    assert facts.read_bytes() == edited  # --check writes nothing

    assert cf.main(render) == 0
    assert capsys.readouterr().out == "written\n"
    assert facts.read_bytes() == original  # only the block rewritten, line ends kept
    assert cf.main([*render, "--check"]) == 0
    assert capsys.readouterr().out == "current\n"
    assert cf.main(render) == 0
    assert capsys.readouterr().out == "unchanged\n"
