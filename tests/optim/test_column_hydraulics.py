"""Offline T-101 hydraulics on synthetic, explicitly identified tray readings."""

import json
import math
from dataclasses import replace

import pytest

from sketch2sim.optim.capex_costing import CostPoint
from sketch2sim.optim.column_hydraulics import (
    ColumnHydraulics,
    Foaming,
    Measurement,
    PhaseLoad,
    SieveGeometry,
    TrayHydraulics,
    assess_column,
)

POINT = CostPoint("search", "run", 1, "final attempt")
NAMES = tuple(f"{n}__Main Tower" for n in range(1, 5))
GEOMETRY = SieveGeometry("sieve", 50, 12, 0.10, "active", "fixture hardware record")
FOAM = Foaming("nonfoaming", "fixture service evidence")


def tray(name, *, ratio=1.62, vapour_kg_s=1.0):
    # At rho_v/rho_l = .01, the first fixture's flow parameter is 0.162.
    liquid = PhaseLoad(
        POINT,
        "T-101",
        name,
        "liquid",
        Measurement(ratio * vapour_kg_s, "kg/s", "liquid mass flow fixture"),
        Measurement(800, "kg/m3", "liquid density fixture"),
        Measurement(0.020, "N/m", "liquid surface tension fixture"),
    )
    vapour = PhaseLoad(
        POINT,
        "T-101",
        name,
        "vapour",
        Measurement(vapour_kg_s, "kg/s", "vapour mass flow fixture"),
        Measurement(8, "kg/m3", "vapour density fixture"),
    )
    return TrayHydraulics(name, liquid, vapour, FOAM)


@pytest.fixture
def inputs():
    return ColumnHydraulics(
        POINT,
        "T-101",
        ("Condenser", *NAMES, "Reboiler"),
        NAMES[:2],
        NAMES[2:],
        "fixture column stage and section bindings",
        GEOMETRY,
        tuple(
            tray(name, vapour_kg_s=flow)
            for name, flow in zip(NAMES, (1, 3, 2, 4), strict=True)
        ),
    )


def assess(inputs, *, scale=1.0, count=4, spacing=0.6096, point=POINT):
    result = assess_column(
        inputs, point, scale_factor=scale, tray_count=count, tray_spacing_m=spacing
    )
    json.dumps(result.as_dict(), allow_nan=False)
    return result


def change_tray(inputs, first):
    return replace(inputs, trays=(first, *inputs.trays[1:]))


def test_seider_comparison_and_governing_internal_trays(inputs):
    result = assess(inputs)
    assert not result.gaps
    assert "Magoulas" in result.source
    report = result.as_dict()
    assert report["fraction_of_flood"] == 0.8
    assert report["point"]["attempt_id"] == POINT.attempt_id
    upper, lower = (report["sections"][name] for name in ("rectifying", "stripping"))
    first = upper["trays"][NAMES[0]]
    assert first["flow_parameter"] == pytest.approx(0.162)
    assert first["capacity_m_s"] == pytest.approx(0.08556, abs=0.000005)
    assert (0.090 - first["capacity_m_s"]) / 0.090 == pytest.approx(0.0493, abs=0.0002)
    assert first["downcomer_fraction"] == pytest.approx(0.106888889)
    assert first["vapour_target_m3_s"] == 0.125
    assert first["flooding_velocity_m_s"] == pytest.approx(
        0.08556 * math.sqrt(99), rel=0.0001
    )
    assert first["diameter_m"] == pytest.approx(0.5116, abs=0.001)
    assert upper["governing_trays"] == [NAMES[1]]
    assert lower["governing_trays"] == [NAMES[3]]
    assert report["governing_sections"] == ["stripping"]
    assert (
        result.diameter_m
        == lower["diameter_m"]
        == pytest.approx(2 * first["diameter_m"])
    )
    assert first["liquid"]["density"]["source"] == "liquid density fixture"
    assert result.diameter_m != 1.5


def test_once_only_scaling_units_and_tied_sections(inputs):
    first = inputs.trays[0]
    liquid = replace(
        first.liquid,
        mass_flow=Measurement(5832, "kg/h", "liquid read"),
        surface_tension=Measurement(20, "mN/m", "liquid read"),
    )
    vapour = replace(first.vapour, mass_flow=Measurement(3600, "kg/h", "vapour read"))
    changed = change_tray(inputs, replace(first, liquid=liquid, vapour=vapour))
    single, scaled = assess(inputs), assess(changed, scale=4)
    assert scaled.diameter_m == pytest.approx(2 * single.diameter_m)
    evidence = scaled.as_dict()["sections"]["rectifying"]["trays"][NAMES[0]]
    assert evidence["liquid"]["mass_flow"]["raw_value"] == 5832
    assert evidence["liquid_target_kg_s"] == pytest.approx(1.62 * 4)
    assert evidence["vapour_target_kg_s"] == 4
    assert evidence["liquid"]["density"]["raw_value"] == 800
    equal = assess(replace(inputs, trays=tuple(tray(name) for name in NAMES)))
    assert equal.as_dict()["governing_sections"] == ["rectifying", "stripping"]
    assert equal.as_dict()["sections"]["rectifying"]["governing_trays"] == list(
        NAMES[:2]
    )


@pytest.mark.parametrize(
    ("change", "reference"),
    [
        ({"open_area_fraction": 0.08}, math.sqrt(1 / 0.9)),
        ({"open_area_fraction": 0.10}, 1),
        ({"open_area_fraction": 0.13}, 1),
        ({"hole_diameter_mm": 13.0}, 1),
        ({"weir_height_mm": math.nextafter(90.0, 0)}, 1),
    ],
)
def test_supported_hardware(inputs, change, reference):
    enhanced = replace(inputs, geometry=replace(GEOMETRY, **change))
    assert assess(enhanced, spacing=0.6).diameter_m == pytest.approx(
        reference * assess(inputs, spacing=0.6).diameter_m
    )


@pytest.mark.parametrize(
    ("change", "gap"),
    [
        ({"tray_type": "valve"}, "sieve"),
        ({"source": " "}, "sourced"),
        ({"weir_height_mm": 90}, "15%"),
        ({"weir_height_mm": -1}, "15%"),
        ({"hole_diameter_mm": 13.00001}, "13 mm"),
        ({"hole_diameter_mm": True}, "13 mm"),
        ({"open_area_fraction": 0.06}, "0.06"),
        ({"open_area_fraction": 1}, "below 1"),
        ({"open_area_fraction": float("nan")}, "0.06"),
        ({"area_basis": "total"}, "active"),
    ],
)
def test_unsupported_or_missing_hardware_returns_gap(inputs, change, gap):
    result = assess(replace(inputs, geometry=replace(GEOMETRY, **change)), spacing=0.6)
    assert result.diameter_m is None and gap in result.gaps[0]
    assert set(result.evidence["sections"]) == {"rectifying", "stripping"}


def test_foaming_selection_changes_diameter(inputs):
    def foam(d):
        return replace(
            inputs,
            trays=tuple(
                replace(t, foaming=Foaming("foaming", "fixture study choice", d))
                for t in inputs.trays
            ),
        )

    assert assess(foam(0.50)).diameter_m / assess(
        foam(0.75)
    ).diameter_m == pytest.approx(math.sqrt(1.5))


@pytest.mark.parametrize(
    "foam",
    [
        None,
        Foaming("unknown", "fixture"),
        Foaming("nonfoaming", ""),
        Foaming("foaming", "fixture"),
        Foaming("foaming", "fixture", 0.49),
        Foaming("foaming", "fixture", 0.76),
        Foaming("nonfoaming", "fixture", 0.6),
        Foaming("nonfoaming", "fixture", True),
    ],
)
def test_even_noncontrolling_tray_needs_supported_foam(inputs, foam):
    result = assess(change_tray(inputs, replace(inputs.trays[0], foaming=foam)))
    assert result.diameter_m is None
    assert result.evidence["sections"]["stripping"]["diameter_m"] > 0
    assert result.evidence["sections"]["rectifying"]["diameter_m"] is None


@pytest.mark.parametrize(
    ("x", "a"), [(0.01, 0.1), (0.1, 0.1), (0.55, 0.15), (1, 0.2), (2, 0.2)]
)
def test_dimensionless_flow_boundaries(inputs, x, a):
    study = change_tray(inputs, tray(NAMES[0], ratio=x * 10))
    result = assess(study)
    assert not result.gaps
    assert result.evidence["sections"]["rectifying"]["trays"][NAMES[0]][
        "downcomer_fraction"
    ] == pytest.approx(a)


@pytest.mark.parametrize("x", [0.0099, 2.001])
def test_extrapolation_is_unpriced(inputs, x):
    result = assess(change_tray(inputs, tray(NAMES[0], ratio=x * 10)))
    assert result.diameter_m is None and "chart interval" in result.gaps[0]


@pytest.mark.parametrize("spacing", [0.1524, 0.9144])
def test_pitch_endpoints_supported(inputs, spacing):
    geom = replace(GEOMETRY, weir_height_mm=20)
    assert assess(replace(inputs, geometry=geom), spacing=spacing).diameter_m > 0


@pytest.mark.parametrize(
    "alter",
    [
        {"point": replace(POINT, attempt_id="failed earlier attempt")},
        {"point": replace(POINT, eval_id=True)},
        {"column": "another column"},
        {"stage_order": ("Condenser", *reversed(NAMES), "Reboiler")},
        {"stage_order": ("Condenser", *NAMES[:-1], "Reboiler")},
        {"selection_source": ""},
        {"rectifying": ()},
        {"stripping": ()},
        {"stripping": (NAMES[3],)},
        {"rectifying": (NAMES[0], NAMES[3])},
    ],
)
def test_reject_wrong_candidate_or_section_selection(inputs, alter):
    assert assess(replace(inputs, **alter)).diameter_m is None


def test_missing_duplicate_and_extraneous_traffic(inputs):
    assert assess(None).diameter_m is None
    missing = assess(replace(inputs, trays=inputs.trays[1:]))
    assert missing.gaps == [f"rectifying {NAMES[0]}: missing tray observations"]
    assert missing.evidence["sections"]["stripping"]["diameter_m"] > 0
    for extra in (inputs.trays[0], tray("Condenser"), tray("Reboiler")):
        assert assess(replace(inputs, trays=(*inputs.trays, extra))).diameter_m is None


@pytest.mark.parametrize(
    "alter",
    [
        {"point": replace(POINT, attempt_id="a different attempt")},
        {"point": replace(POINT, eval_id=True)},
        {"column": "Other"},
        {"stage_name": NAMES[1]},
        {"phase": "vapour"},
        {"mass_flow": Measurement(-32767, "kg/h", "fixture")},
        {"density": Measurement(8, "kg/m3", "fixture")},
        {"density": Measurement(800, "kg/l", "fixture")},
        {"surface_tension": Measurement(0.02, "N/m", " ")},
        {"density": Measurement(float("inf"), "kg/m3", "fixture")},
        {"mass_flow": Measurement(True, "kg/s", "fixture")},
        {"surface_tension": None},
    ],
)
def test_phase_unit_identity_and_failed_reads(inputs, alter):
    first = inputs.trays[0]
    result = assess(
        change_tray(inputs, replace(first, liquid=replace(first.liquid, **alter)))
    )
    assert result.diameter_m is None
    assert result.gaps[0].startswith(f"rectifying {NAMES[0]}")


def test_scale_count_and_extreme_values(inputs):
    for scale in (0, -1, False, float("nan"), 10**1000, 1e308):
        assert assess(inputs, scale=scale).diameter_m is None
    for count in (0, 1, 3, True):
        assert assess(inputs, count=count).diameter_m is None
    for s in (0.1523, 0.9145, False, float("nan")):
        assert assess(inputs, spacing=s).diameter_m is None


def test_surface_tension_correction_and_producer_binding(inputs):
    rows = tuple(
        replace(
            t,
            liquid=replace(
                t.liquid, surface_tension=Measurement(40, "mN/m", "lab record")
            ),
        )
        for t in inputs.trays
    )
    changed = assess(replace(inputs, trays=rows))
    assert changed.diameter_m == pytest.approx(assess(inputs).diameter_m * 2**-0.1)
    report = changed.as_dict()["sections"]["rectifying"]
    assert report["selected_trays"] == list(NAMES[:2])
    assert report["trays"][NAMES[0]]["liquid"]["stage_name"] == NAMES[0]
    assert report["trays"][NAMES[0]]["liquid"]["phase"] == "liquid"
    assert (
        report["trays"][NAMES[0]]["liquid"]["surface_tension"]["source"] == "lab record"
    )


def test_both_missing_sections_identified_and_original_row_order_irrelevant(inputs):
    empty = assess(replace(inputs, trays=()))
    assert empty.diameter_m is None
    assert len(empty.gaps) == 4
    assert any(gap.startswith("rectifying") for gap in empty.gaps)
    assert any(gap.startswith("stripping") for gap in empty.gaps)
    reverse = assess(replace(inputs, trays=tuple(reversed(inputs.trays))))
    assert reverse.as_dict() == assess(inputs).as_dict()


def test_structural_candidate_has_its_own_25_tray_census(inputs):
    names = tuple(f"{n}__Main Tower" for n in range(1, 26))
    all_trays = tuple(
        tray(name, vapour_kg_s=5 if i == 11 else 1) for i, name in enumerate(names)
    )
    profile = replace(
        inputs,
        stage_order=("Condenser", *names, "Reboiler"),
        rectifying=names[:12],
        stripping=names[11:],
        trays=all_trays,
    )
    result = assess(profile, count=25)
    assert result.diameter_m is not None
    assert result.as_dict()["governing_sections"] == ["rectifying", "stripping"]
    for report in result.as_dict()["sections"].values():
        assert report["governing_trays"] == ["12__Main Tower"]
    assert assess(profile, count=24).diameter_m is None
    claimed = replace(profile, trays=(all_trays[0], all_trays[-1]))
    assert assess(claimed, count=25).diameter_m is None
