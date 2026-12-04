"""R-S1: D0's package write in plain words, beside its raw result, on the stand-in.

The advising session's ruling of Thu 3 Dec, 09:25 UTC (for the next amendment). On
machine A, HYSYS refuses a write of the property package name that the fluid package
already holds: ``com_error`` -2147352567 (DISP_E_EXCEPTION) with the inner code
-2147024809 (E_INVALIDARG). So a passed D0 record showed an error text under
``basis_change.writes.package``. The record keeps that raw text and gains one field
beside it, ``package_write_outcome``, which says in plain words what happened.

The change is additive only. The field stands only beside an error text, so a record
whose package write returned ``ok`` is unchanged (``d0_record_sample.json`` among
them). No other key of the record changes, ``writes`` keeps its keys and texts, and
the package is written every time (decision 15 (5)). No HYSYS and no Windows process
is touched: the guard ``no_real_hysys``, imported by name below, is autouse in this
module.
"""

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
# the text of the refusal in R-S1's D0 records of 2 and 3 Dec on machine A (str of
# pywintypes.com_error; the Chinese words are Windows' "Exception occurred.")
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
    """HYSYS on machine A: a write of the name the package already holds raises, and
    a write of another name switches the package."""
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
    # written every time (decision 15 (5)), although the package already holds the name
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
    # the step is still good: the read-back decides, and P3 holds on it
    assert result.species.passed
    assert result.component_order == ("Toluene", "Hydrogen", "Methane", "Benzene")
    json.dumps(record, ensure_ascii=False)


def test_a_record_whose_package_write_returned_ok_is_unchanged():
    # the switch on machine A, and a same-name write that a HYSYS takes (the
    # stand-in's default): no error text, so nothing to explain and no new field; the
    # record equals the old one key by key (d0_record_sample.json among them)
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
    # a write that raised and a read-back other than the choice: change_basis raises
    # that as the error exit, so no passed record holds it
    assert outcome("Peng-Robinson", "NRTL", raised, "NRTL - Ideal") == (
        "The write of NRTL raised; its error is kept in writes.package. The package"
        " reads back NRTL - Ideal, not the choice (NRTL): the basis change is the"
        " error exit."
    )
    # a switch whose write raised, yet the package reads back the choice
    assert outcome("Peng-Robinson", "SRK", raised, "SRK") == (
        "The write of SRK raised; its error is kept in writes.package. The package"
        " reads back SRK, the choice, and the read-back decides."
    )
    # no error text: no field (an ok write; no write recorded)
    assert (
        outcome("Peng-Robinson", "NRTL", {"package": "ok"}, "NRTL - Ideal") == "absent"
    )
    assert outcome("SRK", "SRK", {}, "SRK") == "absent"
