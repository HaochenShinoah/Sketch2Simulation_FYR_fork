from __future__ import annotations

import json

import pytest

from sketch2sim.optim.hysys import com_facts as cf


def _with_entry(tmp_path, probes, sections):
    data = json.loads(cf.REGISTRY_PATH.read_text(encoding="utf-8"))
    entry = dict(data["members"][0])
    entry.update(
        id="made_up_kind.MadeUpMember.get",
        object="made_up_kind",
        member="MadeUpMember",
        access="get",
        status="verified",
        condition="",
        result="A made-up entry of a test.",
        probes=probes,
        sections=sections,
    )
    data["members"].append(entry)
    path = tmp_path / "registry.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_a_probe_20_entry_in_facts_section_31_is_taken(tmp_path):
    registry = cf.load_registry(_with_entry(tmp_path, ["P20"], [31]))
    assert registry.is_verified("made_up_kind", "MadeUpMember", "get")


@pytest.mark.parametrize("probe", ["P21", "P99"])
def test_the_probes_up_to_99_are_taken(tmp_path, probe):
    cf.load_registry(_with_entry(tmp_path, [probe], [60]))


@pytest.mark.parametrize(
    ("probes", "sections"), [(["P100"], [31]), (["P20"], [61]), (["P020"], [31])]
)
def test_beyond_the_widened_range_is_still_refused(tmp_path, probes, sections):
    with pytest.raises(cf.RegistryError):
        cf.load_registry(_with_entry(tmp_path, probes, sections))
