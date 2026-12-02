"""Each component's normal boiling point and molecular weight, read from the open case.

The stage's ``properties`` (:class:`.stage.LoopDeps`): the boiling points order the keys
of the column's split and give its relative volatility; the molecular weights go into
the gate inputs. Every read goes through a member that probe 20 verified (registry
section 31; :data:`READS`): the case's basis manager, its first fluid package (D0's case
holds one), the package's component by name, then ``NormalBoilingPointValue`` (degrees
C, HYSYS's internal unit) and ``MolecularWeightValue``. A read that raises, is not a
finite number, or reads HYSYS's sentinel for an unknown value is left None, with the
error kept beside it; the stage then stops by name (``boiling_points``,
``molecular_weights``). No value is taken from a table or from a case.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from typing import Any

from ..hysys.com_facts import load_registry

READS = (
    ("simulation_case", "BasisManager", "get"),
    ("basis_manager", "FluidPackages.Item", "get"),
    ("fluid_package", "Components.Item", "get"),
    ("component", "NormalBoilingPointValue", "get"),
    ("component", "MolecularWeightValue", "get"),
)
"""The registry entries of the read, in the order of the calls."""

SOURCE = (
    "HYSYS read of the case's fluid package: component.NormalBoilingPointValue (C) and"
    " component.MolecularWeightValue (probe 20, registry section 31)"
)
UNKNOWN = -32767.0
"""HYSYS's sentinel for a value it does not know (registry ``real_variable.IsKnown.get``)."""


def _number(read: Callable[[], Any]) -> tuple[float | None, str | None]:
    try:
        value = float(read())
    except Exception as error:  # noqa: BLE001 - kept beside the missing value
        return None, f"{type(error).__name__}: {error}"
    if not math.isfinite(value) or value == UNKNOWN:
        return None, f"read {value!r}, not a known number"
    return value, None


def read_properties(
    session: Any, components: Sequence[str], *, registry: Any = None
) -> dict[str, dict[str, Any]]:
    """``{component: {"tb_C", "mw", "source"}}`` for each component name, as HYSYS stores
    it (D0's ``component_order``); a value not read is None, with ``errors``."""
    registry = registry if registry is not None else load_registry()
    for kind, member, access in READS:
        registry.require_verified(kind, member, access)
    package = session.case.BasisManager.FluidPackages.Item(0)
    out: dict[str, dict[str, Any]] = {}
    for name in components:
        entry: dict[str, Any] = {"tb_C": None, "mw": None, "source": SOURCE}
        errors: dict[str, str] = {}
        try:
            component = package.Components.Item(name)
        except Exception as error:  # noqa: BLE001 - the component is not in the package
            errors["component"] = f"{type(error).__name__}: {error}"
        else:
            for key, member in (
                ("tb_C", "NormalBoilingPointValue"),
                ("mw", "MolecularWeightValue"),
            ):
                value, why = _number(lambda m=member: getattr(component, m))
                entry[key] = value
                if why:
                    errors[key] = why
        if errors:
            entry["errors"] = errors
        out[name] = entry
    return out
