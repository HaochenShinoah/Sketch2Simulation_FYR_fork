from __future__ import annotations

import json

from sketch2sim.optim.completion_exec import BasisChange, change_basis
from tests.optim.standin_fork_build import (
    StandinComError,
    no_real_hysys,  # noqa: F401 - the autouse guard
    standin_session,
)

CS4_REQUIRED = ["Hydrogen", "Methane", "Benzene", "Toluene"]
REMOVED = ["Ethane", "Propane", "n-Butane", "Nitrogen", "Air"]
MACHINE_A_REFUSAL = (
    "(-2147352567, '发生意外。', (0, None, None, None, 0, -2147024809), None)"
)
OLD_KEYS = [
    "components_before",
    "package_before",
    "reaction_sets",
    "package_written",
    "writes",
    "components_after",
    "package_after",
]


def refuse_the_name_it_holds(world) -> None:
    _, value = world.calls[-1]
    if value == world.package:
        raise StandinComError(MACHINE_A_REFUSAL)


def basis_change(package: str, **options):
    session, world = standin_session(**options)
    result = change_basis(
        session,
        required=CS4_REQUIRED,
        package=package,
        change_timeout_s=60.0,
        release_timeout_s=60.0,
    )
    return result, world


def test_a_refused_write_of_the_package_already_set_is_said_in_plain_words():
    result, world = basis_change(
        "Peng-Robinson", on_package_write=refuse_the_name_it_holds
    )
    assert world.calls.count(("PropertyPackageName", "Peng-Robinson")) == 1
    record = result.change.record()
    assert record["package_before"] == "Peng-Robinson"
    assert record["package_written"] == "Peng-Robinson"
    assert record["package_after"] == "Peng-Robinson"
    assert record["writes"]["package"] == f"StandinComError: {MACHINE_A_REFUSAL}"
    assert record["package_write_outcome"] == (
        "The package was already Peng-Robinson. HYSYS refused the write of the same"
        " name; its error is kept in writes.package. The read-back equals the choice"
        " (Peng-Robinson), and the read-back decides."
    )
    assert result.species.passed
    assert result.component_order == ("Toluene", "Hydrogen", "Methane", "Benzene")
    json.dumps(record, ensure_ascii=False)


def test_a_record_whose_package_write_returned_ok_is_unchanged():
    for package, options in (
        ("SRK", {"on_package_write": refuse_the_name_it_holds}),
        ("Peng-Robinson", {}),
    ):
        result, _ = basis_change(package, **options)
        change = result.change
        record = change.record()
        assert record["writes"]["package"] == "ok"
        assert record == {
            "components_before": list(change.names_before),
            "package_before": "Peng-Robinson",
            "reaction_sets": [],
            "package_written": package,
            "writes": dict(change.writes),
            "components_after": ["Toluene", "Hydrogen", "Methane", "Benzene"],
            "package_after": package,
        }
        assert list(record) == OLD_KEYS


def test_the_field_is_added_beside_writes_and_nothing_else_changes():
    result, _ = basis_change("Peng-Robinson", on_package_write=refuse_the_name_it_holds)
    change = result.change
    record = change.record()
    assert list(record) == [*OLD_KEYS[:5], "package_write_outcome", *OLD_KEYS[5:]]
    assert record["components_before"] == list(change.names_before)
    assert record["reaction_sets"] == []
    assert record["writes"] == dict(change.writes)
    assert set(change.writes) == {
        "add:Benzene",
        *(f"remove:{s}" for s in REMOVED),
        "package",
    }
    assert record["components_after"] == ["Toluene", "Hydrogen", "Methane", "Benzene"]


def test_the_other_outcomes_are_read_from_the_record_alone():
    def outcome(before: str, written: str, writes: dict[str, str], after: str):
        change = BasisChange((), before, (), written, writes, (), after)
        return change.record().get("package_write_outcome", "absent")

    raised = {"package": "StandinComError: x"}
    assert outcome("Peng-Robinson", "NRTL", raised, "NRTL - Ideal") == (
        "The write of NRTL raised; its error is kept in writes.package. The package"
        " reads back NRTL - Ideal, not the choice (NRTL): the basis change is the"
        " error exit."
    )
    assert outcome("Peng-Robinson", "SRK", raised, "SRK") == (
        "The write of SRK raised; its error is kept in writes.package. The package"
        " reads back SRK, the choice, and the read-back decides."
    )
    assert (
        outcome("Peng-Robinson", "NRTL", {"package": "ok"}, "NRTL - Ideal") == "absent"
    )
    assert outcome("SRK", "SRK", {}, "SRK") == "absent"
