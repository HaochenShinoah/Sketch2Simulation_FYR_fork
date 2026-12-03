"""The registry of COM members (hysys_com_facts.json) and its rendering into the facts file."""

from __future__ import annotations

import copy
import inspect
import json
import re
from pathlib import Path

import pytest

from sketch2sim.optim.hysys import com_facts as cf

FACTS = (
    Path(__file__).resolve().parents[2]
    / "docs"
    / "optimization"
    / "HYSYS_COM_OPTIMIZATION_FACTS.md"
)
"""The facts file, named by the test: the module that the chain imports for its registry
names no path of it (P-S1's count, amendment 28, 28.2), and its command takes it as
``--facts``."""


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
            lambda d: d["members"][0].update(probes=["P100"]),
            "probes is a non-empty list",
        ),
        (
            lambda d: d["members"][0].update(probes=["P999"]),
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
            lambda d: d["members"][0].update(sections=[61]),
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


def test_only_the_approved_run_tokens_are_accepted(tmp_path):
    data = copy.deepcopy(SYNTHETIC)
    data["members"][0].update(
        probes=["P11", "R2", "R3", "R4", "R5", "R6", "E1"],
        sections=[23, 25, 26, 27, 28, 29],
    )
    member = load(tmp_path, data).members[0]
    assert member.probes == ("P11", "R2", "R3", "R4", "R5", "R6", "E1")
    assert member.sections == (23, 25, 26, 27, 28, 29)
    for token in (
        "R1",
        "R7",
        "E0",
        "E2",
        "E01",
        "E10",
        "e1",
        "E1 ",
        "R06",
        "R60",
        "r6",
        "R6 ",
        "R20",
        "R30",
        "R40",
        "R50",
        "R05",
        "r2",
        "r3",
        "r4",
        "r5",
        "R5 ",
    ):
        data["members"][0].update(probes=[token])
        path = tmp_path / "bad.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        with pytest.raises(
            cf.RegistryError, match="P1 ... P99, R2, R3, R4, R5, R6, E1 or TLB"
        ):
            cf.load_registry(path)


# --------------------------------------------------------------------------- the shipped registry
@pytest.fixture(scope="module")
def shipped():
    return cf.load_registry()


def test_the_shipped_registry_loads_and_names_its_version(shipped):
    assert shipped.hysys == "Aspen HYSYS V11 (build 110395)"
    statuses = {m.status for m in shipped.members}
    assert statuses == {"verified", "negative", "tlb"}
    # Section 29 records the first paid E1 evaluation of the accepted Run 6 base;
    # section 31 records probe 20 (section 30 cites no registry entry); section 32 the
    # four facts of stream R-S1's tries of 2 December; section 33 probe 32; section 34
    # probe 33.
    assert all(1 <= s <= 34 for m in shipped.members for s in m.sections)


def test_first_e1_cites_only_the_three_measured_members(shipped):
    observed = {m.id: m for m in shipped.members if "E1" in m.probes}
    assert set(observed) == {
        "material_stream.Temperature.GetValue.call.3",
        "material_stream.ComponentMolarFractionValue.get",
        "tray_section.TopStageTemperature.GetValue.call",
    }
    assert all(m.status == "verified" and 29 in m.sections for m in observed.values())
    bed = observed["material_stream.Temperature.GetValue.call.3"]
    assert bed.probes == ("E1",) and bed.sections == (29,)
    assert "655.003044508237 °C on R-101 Bed 1 Outlet" in bed.result
    assert "655.0006430884382 °C on Reactor Effluent" in bed.result
    product = observed["material_stream.ComponentMolarFractionValue.get"]
    assert product.probes == ("P1", "P2", "E1") and product.sections == (3, 29)
    assert "S15 stream named Benzene was 0.9949999893968319" in product.result
    tray = observed["tray_section.TopStageTemperature.GetValue.call"]
    assert tray.probes == ("P2", "P6", "E1") and tray.sections == (5, 10, 29)
    assert "Main Tower costing read returned 112.76568152982554 °C" in tray.result


def test_run3_marks_only_the_readable_held_law_members_verified(shipped):
    held = {
        m.member: m
        for m in shipped.members
        if "R3" in m.probes and m.object == "kinetic_reaction"
    }
    verified = {
        "ComponentForwardOrderValue",
        "ComponentReverseOrderValue",
        "Basis",
        "BasisUnits",
        "RateUnits",
        "ReactionPhase",
    }
    negative = {
        "ReactantStoichCoefValue",
        "ForwardFrequencyFactor",
        "ForwardActivationEnergy",
        "ForwardTemperatureExponent",
        "ReverseFrequencyFactor",
        "ReverseActivationEnergy",
        "ReverseTemperatureExponent",
        "HeatOfReactionValue",
    }
    assert all(held[name].status == "verified" for name in verified)
    assert all(held[name].status == "negative" for name in negative)
    assert all(25 in held[name].sections for name in verified | negative)
    assert "(-1, -32767, -32767, -32767)" in held["ReactantStoichCoefValue"].result


def test_run4_keeps_held_and_fresh_law_evidence_separate(shipped):
    r4 = [m for m in shipped.members if "R4" in m.probes]
    assert all(26 in m.sections for m in r4)
    law = [m for m in r4 if m.object == "kinetic_reaction"]
    held = {m.member: m for m in law if "R3" in m.probes}
    released = {m.member: m for m in law if "first solver release" in m.condition}
    assert len(held) == 14
    assert set(released) == set(held) | {"Reactants.Names", "BaseComponent"}
    assert all(m.status == "verified" for m in released.values())
    assert sum(m.status == "negative" for m in held.values()) == 8
    assert held["ReactantStoichCoefValue"].status == "negative"
    assert "(-1, -1, 1, 1)" in released["ReactantStoichCoefValue"].result
    bed_sets = [m for m in r4 if m.object == "pfr" and m.member == "ReactionSet"]
    assert len(bed_sets) == 3
    assert all(m.status == "verified" for m in bed_sets)
    assert any(m.access == "put" and "ReactionSets.Add" in m.result for m in bed_sets)
    assert any(m.access == "get" and "while held" in m.condition for m in bed_sets)
    assert any(
        m.access == "get" and "after the first release" in m.condition for m in bed_sets
    )


def test_column_profile_evidence_distinguishes_raw_endpoints_and_temperature(shipped):
    for member, raw in (
        ("NetMolarVapourFlowsValue", "−32767"),
        ("NetMolarLiquidFlowsValue", "0"),
    ):
        entries = shipped.find("column_flowsheet", member, "get")
        measured = [m for m in entries if m.probes == ("P5",)]
        assert len(measured) == 1
        assert measured[0].status == "negative"
        assert "unconverged" in measured[0].condition
        assert raw in measured[0].result
        assert not shipped.is_verified("column_flowsheet", member, "get")
    assert all(
        m.status == "tlb"
        for m in shipped.find("column_flowsheet", "NetMolarLiquidFlows", "get")
    )
    (temp,) = shipped.find("tray_section", "TopStageTemperature.GetValue", "call")
    assert temp.status == "verified" and temp.probes == ("P2", "P6", "E1")
    assert "102.368" in temp.result and "104.165" in temp.result


# The COM members HysysSession uses (sketch2sim/optim/hysys/session.py): each must be
# verified. The diagnostic read of CanSolve has its own condition-specific evidence.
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


def test_run5_records_conditional_access_without_promoting_unexecuted_writes(shipped):
    observed = [m for m in shipped.members if "R5" in m.probes]
    assert observed and all(27 in m.sections for m in observed)
    (getter,) = [
        m
        for m in observed
        if (m.object, m.member, m.access) == ("solver", "CanSolve", "get")
    ]
    assert getter.status == "verified" and "P16" in getter.probes
    assert "False under the hold and True after release" in getter.result
    assert any(
        m.object == "application"
        and m.member == "SimulationCases.Open"
        and "read lock" in m.condition
        for m in observed
    )
    assert any(
        m.object == "simulation_case"
        and m.member == "Close"
        and "Close(False)" in m.result
        for m in observed
    )
    assert ("compressor", "CompAdiabaticEffValue", "get") in {
        (m.object, m.member, m.access) for m in observed
    }
    assert all(
        m.member != "Run"
        and (m.object, m.member, m.access)
        != ("compressor", "CompAdiabaticEffValue", "put")
        for m in observed
    )

    # the save the session makes is the verified one: with the solver free
    conditions = {
        m.condition: m.status for m in shipped.find("simulation_case", "SaveAs", "call")
    }
    assert conditions["with the solver free"] == "verified"
    assert "negative" in conditions.values()  # held after structural changes (probe 11)


def test_measured_pfr_volume_getter_preserves_p10_write_conditions(shipped):
    volume = next(m for m in shipped.members if m.id == "pfr.TotalVolume.GetValue.call")
    assert volume.id == "pfr.TotalVolume.GetValue.call"
    assert volume.status == "verified" and volume.probes == ("P16", "R5")
    assert volume.sections == (24, 27) and '"m3"' in volume.condition
    assert "31.038073392511983" in volume.result
    assert "12.428427836366676" in volume.result
    for member, access in (
        ("TotalVolume.SetValue", "call"),
        ("TotalVolumeValue", "put"),
    ):
        writes = shipped.find("pfr", member, access)
        assert {m.status for m in writes} == {"verified", "negative"}
        assert all(m.probes == ("P10",) for m in writes)


def test_run6_reports_add_and_item_outcomes_before_and_after_release(shipped):
    recorded = [m for m in shipped.members if "R6" in m.probes]
    assert recorded and all(28 in m.sections for m in recorded)
    held = [
        m
        for m in recorded
        if m.object == "kinetic_reaction" and "while held" in m.condition
    ]
    add_only = {m.member: m for m in held if m.condition.endswith("Reactions.Add")}
    item_only = {
        m.member: m
        for m in held
        if m.condition.endswith("Reactions.Item lookup")
        and "Reactions.Add" not in m.condition
    }
    differing = {
        "ReactantStoichCoefValue",
        "ForwardFrequencyFactor",
        "ForwardActivationEnergy",
        "ForwardTemperatureExponent",
        "ReverseFrequencyFactor",
    }
    assert set(add_only) == set(item_only) == differing
    assert all(m.status == "negative" for m in add_only.values())
    assert all(m.status == "verified" for m in item_only.values())
    assert "(−1, −32767, −32767, −32767)" in add_only["ReactantStoichCoefValue"].result
    assert "(-1, -1, 1, 1)" in item_only["ReactantStoichCoefValue"].result
    shared = {m.member: m for m in held if "Reactions.Add and" in m.condition}
    assert shared["HeatOfReactionValue"].status == "negative"
    assert shared["ReverseActivationEnergy"].status == "verified"
    assert shared["ReverseTemperatureExponent"].status == "verified"
    fresh = {
        m.member: m for m in recorded if "after first-release quiescence" in m.condition
    }
    assert len(fresh) == 19
    assert all(
        m.status == "verified" and "reopened" in m.condition for m in fresh.values()
    )
    assert "-41952" in fresh["HeatOfReactionValue"].result
    assert "HDA Catalytic Set" in fresh["ReactionSet"].result


def test_run6_records_two_physical_endpoints_and_case_identity(shipped):
    observed = {
        m.member: m for m in shipped.members if "R6" in m.probes and m.object == "pfr"
    }
    volume = observed["TotalVolume.GetValue"]
    assert volume.access == "call" and volume.status == "verified"
    assert (
        "31.038073392511983" in volume.result and "12.428427836366676" in volume.result
    )
    assert all(
        "reopened" in observed[k].condition
        for k in ("TotalVolume.GetValue", "VoidFraction")
    )
    (opened,) = [
        m
        for m in shipped.find("application", "SimulationCases.Open", "call")
        if "R6" in m.probes
    ]
    assert (
        "QueryInterface(IID_IUnknown)" in opened.result and "differed" in opened.result
    )
    (water,) = [
        m for m in shipped.find("column", "TopWaterProduct", "get") if "R6" in m.probes
    ]
    assert water.status == "negative" and "E_FAIL" in water.result
    assert not any(
        "R6" in m.probes for m in shipped.find("column_flowsheet", "Run", "call")
    )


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


# The module that the chain imports for its registry names no path of the facts file, a
# bench file (STRUCTURE.md section 10; P-S1's count of night build 4: B-S1's hit at
# com_facts.py:33; amendment 28, 28.2): who renders into the file or checks it names it.
def test_the_registry_module_names_no_path_of_the_facts_file():
    assert not hasattr(cf, "FACTS_PATH")
    path = inspect.signature(cf.write_into_facts_file).parameters["path"]
    assert path.default is inspect.Parameter.empty


# render and render --check need --facts PATH; without it, argparse's usage error
# (exit 2)
@pytest.mark.parametrize("argv", [["render"], ["render", "--check"]])
def test_render_without_facts_is_a_usage_error(argv, capsys):
    with pytest.raises(SystemExit) as stop:
        cf.main(argv)
    assert stop.value.code == 2
    assert "--facts" in capsys.readouterr().err


def test_the_facts_file_holds_the_rendered_registry(shipped):
    text = FACTS.read_text(encoding="utf-8")
    assert cf.rendered_block(text) == cf.render_markdown(shipped)


# The command, on a copy of the facts file with either line end and the shipped registry:
# --check finds the copy current, then stale after a hand edit inside the block, and
# writes nothing; render restores the copy byte for byte; both then agree it is current.
@pytest.mark.parametrize("eol", [b"\n", b"\r\n"])
def test_render_and_render_check_on_a_copy_of_the_facts_file(tmp_path, capsys, eol):
    original = FACTS.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", eol)
    facts = tmp_path / FACTS.name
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
