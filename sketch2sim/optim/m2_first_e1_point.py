"""The authenticated cs4 operating point for the isolated first E1 evaluation."""

from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from uuid import UUID

from . import m2_first_e1_attestation as attestation
from . import m2_run6_evidence as run6
from . import specification, variables
from .m2_invocation import (
    MissingSource,
    OwnedFolder,
    checked_bytes,
    require,
    safe,
    stable_reader,
)
from .settings.loader import canonical_json

# Registered endpoint bytes from Run 6's closed measurement.json. The producer
# supplies the operating conditions. Reopening its saved copy verifies persistence.
_REPORTS = Path("C:/work/S2S_codex_work/runs/x2_run6_20261130T202437825")
_REPORT_SHA = {
    "producer": "8ee1d3abbf37b7952c03b9bd710870b4be8bb0b4fdcc6dff0b0df5ff4dcd18c9",
    "reopened": "281a2f62bacfb6cd2806075dec003a64a4750672d121700e4090f2cd63a62e72",
}
_CATALOGUE = run6.ROOT / "tests/optim/fixtures/cs4_inputs/variables.json"
_CATALOGUE_SHA = "ac93132f82311a40a10898d4f34acf55bf59e460f9ee4a599402ee6c44cbd064"
_COLUMN = ("column_flowsheet", "T-101 Benzene Column", "MaximumIterations")
_FEEDS = MappingProxyType({"S1": "toluene", "S3": "hydrogen"})
_CREDITS = ("S16", "S17", "S19")


def _number(value, label):
    require(
        type(value) in (int, float) and math.isfinite(value) and value != -32767,
        f"missing finite Run 6 measurement of {label}",
    )
    return value


def _tee_split(streams, branches):
    flows = [_number(streams[n]["F_kgmole_h"], n) for n in branches]
    require(all(f >= 0 for f in flows) and sum(flows) > 0, "invalid tee branch flows")
    return flows[1] / sum(flows)


def _observe(report, plan):
    """Extract the same quantities independently at the two signed endpoints."""
    survey = report["survey"]
    expected = {"missing": 0, "outside": 0, "within": 208}
    require(
        not survey["problems"]
        and survey["counts"] == {"first_return": expected, "saved": expected},
        "the Run 6 endpoint lacks its two complete comparisons",
    )
    snapshot = survey["snapshot"]
    streams = snapshot["streams"]
    names = plan.d0.streams
    reference = _number(streams[names["S1"]]["F_kgmole_h"], "reference toluene feed")
    hydrogen = _number(streams[names["S3"]]["F_kgmole_h"], "whole hydrogen feed")
    require(reference > 0 and hydrogen > 0, "invalid Run 6 fresh feed")
    column = snapshot["column"]
    recovery = column["specs"]["Benzene Recovery"]
    require(recovery["active"] is True, "the measured recovery goal is inactive")
    x = {
        "H101_Tout": streams["Heated Feed"]["T_C"],
        "purge": _tee_split(streams, (names["S8"], names["S16"])),
        "H2_to_tol_fresh": hydrogen / reference,
        "T101_rec": recovery["goal"],
        "T101_P": column["top_kPa"],
        "E102_Tout": streams["Cooled Reactor Effluent"]["T_C"],
    }
    areas, voids = {}, {}
    for index, bed in enumerate(plan.beds, 1):
        key = f"R101_V{index}"
        measured = snapshot["reactor"]["beds"][bed.hysys_name]
        diameter = _number(measured["D_m"], f"{key} diameter")
        tubes = _number(measured["tubes"], f"{key} tube count")
        area = math.pi / 4 * diameter**2 * tubes
        volume = _number(measured["V_m3"], f"{key} volume")
        require(
            diameter == bed.diameter
            and tubes == 1
            and volume == measured["L_m"] * area
            and volume == bed.volume
            and measured["void_fraction"]
            == report["core"]["void_fractions"][bed.hysys_name]
            and measured["segments"] == bed.segments
            and measured["dP_kPa"] == bed.pressure_drop
            and measured["heat_flow_kW"] == 0,
            f"inconsistent Run 6 geometry or controls for {key}",
        )
        x[key], areas[key], voids[key] = volume, area, measured["void_fraction"]
    x = {key: _number(value, key) for key, value in x.items()}
    settings = {}
    for name in plan.recycles:
        observed = snapshot["recycles"][name]
        for member in specification.SENSITIVITY_MEMBERS:
            key = member.removesuffix("SensitivityValue")
            value = _number(observed["sensitivities"][key], f"{name}.{member}")
            require(value == 1, f"wrong Run 6 sensitivity for {name}.{member}")
            settings[("recycle", name, member)] = value
        require(observed["max"] == 100, f"wrong Run 6 recycle cap for {name}")
        settings[("recycle", name, "MaximumIterationsValue")] = observed["max"]
    require(
        len(settings) == 14 and type(column["cap"]) is int and column["cap"] == 10_000,
        "missing Run 6 recycle settings or measured column cap",
    )
    settings[_COLUMN] = column["cap"]
    return {
        "x": x,
        "stages": _number(column["trays"], "T101_N"),
        "quench": _tee_split(streams, (names["S5"], names["S7"])),
        "areas": areas,
        "voids": voids,
        "reference": reference,
        "settings": settings,
        "duties": {
            uid: _number(snapshot["duties_kW"][plan.d0.energy_streams[uid]], uid)
            for uid in ("H-101", "E-102")
        },
        "drum_flow": _number(streams["Drum Liquid"]["F_kgmole_h"], "Drum Liquid"),
        "vent_flow": _number(streams["V-101 Vent"]["F_kgmole_h"], "V-101 Vent"),
    }


def _catalogue(plan, point):
    template = variables.parse_variables(
        json.loads(checked_bytes(_CATALOGUE, _CATALOGUE_SHA))
    )
    data = variables.with_initial(template, {**point["x"], "T101_N": point["stages"]})

    def reference(read):
        require(
            (read.object, read.name, read.member, read.unit)
            == ("stream", "Drum Liquid", "MolarFlow", "kgmole/h"),
            "the D0 added-outlet reference differs",
        )
        return point["drum_flow"]

    outlets = specification._thaw(plan.d0.record["completion"]["add_outlets"])
    data["constraints"].extend(variables.outlet_entries(outlets, reference))
    for uid, magnitude in point["duties"].items():
        require(magnitude > 0, f"invalid Run 6 duty scale for {uid}")
        data["constraints"].append(
            {
                "id": f"{uid.replace('-', '').lower()}_duty_sign",
                "kind": "outcome",
                "class": "measurable",
                "type": "duty_sign",
                "read": {
                    "object": "energy_stream",
                    "name": plan.d0.energy_streams[uid],
                    "member": "HeatFlow",
                    "unit": "kW",
                },
                "limit": {"value": 0, "unit": "kW", "sign": "positive"},
                "source": f"MANIFEST_SCHEMAS §6 and {uid}'s Run 6 energy-stream direction",
                "slack_scale": {
                    "value": magnitude,
                    "unit": "kW",
                    "from": f"Run 6 producer, {plan.d0.energy_streams[uid]} HeatFlow",
                },
            }
        )
    parsed = variables.parse_variables(data)
    require(
        len(parsed.constraints) == 10
        and {v.id for v in parsed.variables} == set(point["x"])
        and all(v.lower is None and v.upper is None for v in parsed.all_variables()),
        "the first-E1 catalogue must retain its ten constraints and open ranges",
    )
    return parsed


@dataclass(frozen=True, slots=True, init=False)
class FirstE1Point:
    """A measured single-point capability. Only verified producer and reopen evidence construct it."""

    manifest_sha256: str
    d1_run_id: str
    base_sha256: str
    base_path: Path
    base_size: int
    manifest_file_sha256: str
    registration: str
    _variables_json: bytes
    _gate_json: bytes
    x: Mapping[str, float]
    stages: int
    d1_column_cap: int
    quench_name: str
    quench_splits: tuple[float, float]
    search_settings: Mapping
    reporting_settings: Mapping
    bed_areas_m2: Mapping[str, float]
    bed_void_fractions: Mapping[str, float]
    reference_flows_kgmole_h: Mapping[str, float]

    def __init__(self, base, plan):
        require(
            type(base.profile) is run6.Run6Profile
            and base.profile.plan_digest == run6.REGISTERED_PLAN_SHA256
            and run6.plan_sha256(plan) == base.profile.plan_digest,
            "the first-E1 point requires the qualified Run 6 plan",
        )
        endpoints = {
            phase: json.loads(checked_bytes(_REPORTS / f"{phase}_report.json", sha))
            for phase, sha in _REPORT_SHA.items()
        }
        producer = endpoints["producer"]
        outputs = producer["d1_outputs"]
        require(
            base.profile.base_identity == outputs["base.hsc"]
            and base.size == outputs["base.hsc"]["size"]
            and base.sha256 == outputs["base.hsc"]["sha256"]
            and base.manifest["manifest_sha256"] == plan.manifest_sha256
            and run6.same(base.manifest, specification._thaw(plan.manifest))
            and run6.same(
                base.record,
                json.loads(
                    checked_bytes(
                        base.path.with_name("d1_record.json"),
                        outputs["d1_record.json"]["sha256"],
                    )
                ),
            )
            and run6.same(base.match, producer["core"]["match_report"])
            and run6.same(base.observed_voids, producer["core"]["void_fractions"]),
            "the supplied Run 6 producer, manifest or physical record differs",
        )
        for phase, endpoint in endpoints.items():
            require(
                endpoint["phase"] == phase
                and endpoint["profile"] == run6.PROFILE
                and endpoint["d1_run_id"] == base.record["run_id"]
                and endpoint["registration_uuid"] == producer["registration_uuid"]
                and Path(endpoint["saved_case_path"]) == base.path
                and endpoint["saved_case_sha256"] == base.sha256,
                f"the {phase} endpoint belongs to another Run 6 source",
            )
        point = _observe(producer, plan)
        require(
            point == _observe(endpoints["reopened"], plan),
            "Run 6 physical endpoints disagree",
        )
        require(
            point["stages"] == 25 and point["vent_flow"] == 0,
            "wrong Run 6 structural count or vent flow",
        )
        tees = base.manifest["units"]
        for uid, paths, value in (
            ("TEE_FROM_C-101A/B", ("S5", "S7"), point["quench"]),
            ("TEE_FROM_V-102_OVERHEAD", ("S8", "S16"), point["x"]["purge"]),
        ):
            name = plan.d0.operation_of(uid)[0]
            rows = [
                w
                for w in base.record["objects"][name]["writes"]
                if w["member"] == "SplitsValue"
            ]
            splits = tees[uid]["splits"]
            require(
                len(rows) == 1
                and rows[0]["ok"] is True
                and rows[0]["products"] == [plan.d0.streams[port] for port in paths]
                and [s["to"] for s in splits] == list(paths)
                and rows[0]["read_back"]
                == [s["fraction"] for s in splits]
                == [1 - value, value],
                f"the measured and declared split differ for {uid}",
            )
        require(
            tees["TEE_FROM_C-101A/B"]["splits"][1]["role"] == "fixed",
            "quench must stay fixed",
        )
        catalogue = _catalogue(plan, point)
        reporting = point["settings"]
        for name, value in {
            "manifest_sha256": plan.manifest_sha256,
            "d1_run_id": base.record["run_id"],
            "base_sha256": base.sha256,
            "base_path": base.path,
            "base_size": base.size,
            "manifest_file_sha256": outputs["spec_manifest.json"]["sha256"],
            "registration": producer["registration_uuid"],
            "_variables_json": canonical_json(catalogue.as_json()),
            "_gate_json": canonical_json(plan.gate_inputs.model_dump(mode="json")),
            "x": MappingProxyType(point["x"]),
            "stages": int(point["stages"]),
            "d1_column_cap": reporting[_COLUMN],
            "quench_name": plan.d0.operation_of("TEE_FROM_C-101A/B")[0],
            "quench_splits": (1 - point["quench"], point["quench"]),
            "search_settings": MappingProxyType({**reporting, _COLUMN: 1000}),
            "reporting_settings": MappingProxyType(reporting),
            "bed_areas_m2": MappingProxyType(point["areas"]),
            "bed_void_fractions": MappingProxyType(point["voids"]),
            "reference_flows_kgmole_h": MappingProxyType(
                {"H2_to_tol_fresh": point["reference"]}
            ),
        }.items():
            object.__setattr__(self, name, value)

    @property
    def variables(self):
        return variables.parse_variables(json.loads(self._variables_json))

    @property
    def feed_materials(self):
        return _FEEDS

    @property
    def credited_stream_ids(self):
        return _CREDITS

    def check_catalogue(self, manifest_sha256, catalogue, base_case_id):
        require(
            manifest_sha256 == self.manifest_sha256
            and canonical_json(catalogue.as_json()) == self._variables_json,
            "first-E1 manifest, structural count or operating catalogue differs",
        )
        require(
            isinstance(base_case_id, str)
            and base_case_id.startswith(attestation.PREFIX),
            "first-E1 requires its dedicated base identity",
        )
        value = base_case_id.removeprefix(attestation.PREFIX)
        try:
            identifier = UUID(value)
        except ValueError as error:
            raise MissingSource("invalid first-E1-only UUID") from error
        require(
            identifier.version == 4
            and str(identifier) == value
            and value != self.registration,
            "invalid first-E1-only UUID",
        )

    def variables_identity(self, base_case_id):
        """Bind the open catalogue to this paid single-point study, unlike a bounded search domain."""
        return hashlib.sha256(
            canonical_json(
                {
                    "purpose": "cs4-run6-first-e1-single-point-v1",
                    "base_case_id": base_case_id,
                    "d1_run_id": self.d1_run_id,
                    "base_sha256": self.base_sha256,
                    "registration": self.registration,
                    "qualification": run6.REGISTERED_PLAN_SHA256,
                    "endpoint_sha256": _REPORT_SHA,
                    "catalogue_sha256": hashlib.sha256(
                        self._variables_json
                    ).hexdigest(),
                    "fixed_quench_splits": self.quench_splits,
                }
            )
        ).hexdigest()

    def search_identity(self, base_case_id, variables, settings):
        """Return E1's ordinary four A11b fields, with the fixed-point domain as their source."""
        from .evaluator import SearchIdentity

        return SearchIdentity._for_evaluator(
            self.manifest_sha256,
            variables,
            settings,
            point=self,
            base_case_id=base_case_id,
        )[0]

    def check_evaluator(self, inputs, search, reporting, areas, voids, flows):
        require(
            canonical_json(inputs.model_dump(mode="json")) == self._gate_json
            and search == self.search_settings
            and reporting == self.reporting_settings
            and areas == self.bed_areas_m2
            and voids == self.bed_void_fractions
            and flows == self.reference_flows_kgmole_h,
            "first-E1 gate, Run 6 controls, geometry or feed differs",
        )

    def check_invocation(self, run_id, base_case_id, settings_digest, identity):
        """Authenticate the still-open original C0 and the frozen settings that E1 uses."""
        from .search_evidence import verified_invocation_settings

        study = attestation.STUDY
        folder = OwnedFolder(study.parent, study.name)
        folder.run_id = run_id
        try:
            registered = attestation._study(
                folder, fresh=False, expected_id=base_case_id
            )
            entries = folder.read_manifest()["invocations"]
            require(
                len(entries) == 1
                and "ended" not in entries[0]
                and entries[0].get("run_id") == run_id
                and entries[0].get("base_case_id") == base_case_id
                and entries[0].get("settings_sha256") == settings_digest
                and entries[0].get("settings_identity_sha256")
                == identity.settings_identity_sha256,
                "first-E1 requires its one open C0 invocation and original frozen settings",
            )
            frozen = verified_invocation_settings(
                folder, (), identity, current_run_id=run_id, base_case_id=base_case_id
            )[run_id]
            require(
                frozen["sha256"] == settings_digest,
                "the first-E1 frozen C0 settings differ from the evaluator",
            )
        except (OSError, ValueError) as error:
            raise MissingSource(
                f"first-E1 original C0 verification failed: {error}"
            ) from error
        return registered

    def check_paths(
        self, run_id, base_case_id, folder, base_path, identity, settings_digest, pin
    ):
        """Check the pinned issuance under the outer M2 lease without re-running its audit."""
        study = attestation.STUDY
        path = safe(study / "inputs" / attestation.FILENAME)
        require(
            type(pin) is attestation.FirstE1Pin
            and pin.path == str(path)
            and isinstance(run_id, str)
            and run_id.isascii()
            and run_id.replace("-", "").replace("_", "").isalnum()
            and safe(Path(folder)) == study / "search" / identity.search_id
            and safe(Path(base_path)) == study / "m2_work" / run_id / "base.hsc",
            "first-E1 requires its request pin, dedicated ledger and working copy",
        )
        with stable_reader(path) as stream:
            require(
                attestation.FirstE1Pin(str(path), **run6.identity(stream)) == pin,
                "the first-E1 request pin differs from the held attestation",
            )
            stream.seek(0)
            record = json.load(stream)
        registered = self.check_invocation(
            run_id, base_case_id, settings_digest, identity
        )
        require(
            registered["c0_run_id"] == run_id
            and isinstance(record, dict)
            and type(record.get("version")) is int
            and record.get("version") == 1
            and record.get("purpose") == "first-e1"
            and record.get("saved_producer") == str(self.base_path)
            and record.get("saved_size") == self.base_size
            and record.get("manifest_file_sha256") == self.manifest_file_sha256
            and record.get("run6_registration_uuid") == self.registration
            and record.get("binding")
            == {
                "base_case_id": base_case_id,
                "d1_run_id": self.d1_run_id,
                "base_sha256": self.base_sha256,
                "manifest_sha256": self.manifest_sha256,
            }
            and record.get("study") == registered,
            "the pinned first-E1 base or C0 does not identify this evaluation",
        )


def build_first_e1_point(base, plan) -> FirstE1Point:
    """Build the single native E1 operating point without opening a simulator or creating a study."""
    return FirstE1Point(base, plan)
