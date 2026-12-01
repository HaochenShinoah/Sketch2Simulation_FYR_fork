"""Personal, one-use host for the first E1 evaluation of the saved Run 6 point.

Importing this file performs no file, process, COM or network operation. The
owner paste, supervisor and private worker each independently enforce the
identity and time of the one registered attempt.
"""

from __future__ import annotations

import contextlib
import ctypes
import datetime as dt
import functools
import hashlib
import importlib.abc
import importlib.util
import json
import math
import os
import re
import secrets
import subprocess
import sys
import threading
import time
import types
import uuid
from collections.abc import Callable
from pathlib import Path
from types import MappingProxyType, SimpleNamespace

HOST = Path(__file__).absolute()
HERE = HOST.parent
ROOT = HERE.parents[1]
DRIVER = HERE / "hysys_cs4_first_e1_base.py"
R6 = HERE / "hysys_owner_conditioned_d1_host.py"
R6_SHA = "0bfd76ed8ca2d9c9f9f6823f7fa023d04dfe1dbdb347c885d01d65183c36d076"
R6_UUID = "2c819138-3d9a-48ff-86b8-7f84ee3493bf"
D1_RUN = "20261130T202437Z-d2037d"
PROFILE = "cs4-first-e1-run6-v1"
STUDY = ROOT / "runs/cs4_first_e1_run6"
LEGACY_RESERVATION = ROOT / "runs/first_e1_host_run6"
RESERVATION = ROOT / "runs/first_e1_host_run6_attempt3"
LOG_ROOT = Path("C:/work/S2S_codex_work/runs")
LEGACY_CLAIM = LOG_ROOT / "x2_first_e1_attempt.json"
PREVIOUS_CLAIM = LOG_ROOT / "x2_first_e1_attempt2_claim.json"
PREVIOUS_RESERVATION = ROOT / "runs/first_e1_host_run6_attempt2"
PREVIOUS_TICKET = LOG_ROOT / "x2_first_e1_attempt2_preflight.json"
PREVIOUS_DIAGNOSIS = LOG_ROOT / "x2_first_e1_attempt2_diagnosis.json"
PREVIOUS_TICKET_SHA = "180f5e58ada8d037fc2edc577f633d9f1ffc35e5d172bf2b4ad2a248b88400b4"
PREVIOUS_DIAGNOSIS_SHA = (
    "3cb3e0b88ed240aa54e3201bd7ccc0f55e8777e431d487a9a02aee81433e450e"
)
CLAIM = LOG_ROOT / "x2_first_e1_attempt3_claim.json"
TICKET = LOG_ROOT / "x2_first_e1_attempt3_preflight.json"
DIAGNOSIS = LOG_ROOT / "x2_first_e1_attempt3_diagnosis.json"
ATTEMPT = "first-e1-run6-attempt3"
R6_BATCH = LOG_ROOT / "x2_run6_20261130T202437825"
R6_OUTPUT = ROOT / "runs/m1_cs4/d1" / D1_RUN
MARKER = Path(
    "C:/Users/haoch/AppData/Local/Claude-Data/claude_pzs8sxrjxfjjc/side-session-notes/local_32b3db0d-3163-4422-8584-e6563abb5390/HYSYS_RUN_IN_PROGRESS.md"
)
PROJECT_MARKER = ROOT / "logs/codex_notes/HYSYS_RUN_IN_PROGRESS.md"
INTERPRETER = ROOT / ".venv/Scripts/python.exe"
BASE_PYTHON = Path(r"C:\Users\haoch\AppData\Local\Python\pythoncore-3.13-64\python.exe")
R6_BASE_SHA = "7eeda86b51312ef9641214b42dc6c658af2a8d6c21d7183d8a838638616dc7f7"
TEMPLATE = "tests/optim/fixtures/cs4_inputs/variables.json"
TEMPLATE_SHA = "ac93132f82311a40a10898d4f34acf55bf59e460f9ee4a599402ee6c44cbd064"
R6_REPORTS = {
    "producer_report.json": "8ee1d3abbf37b7952c03b9bd710870b4be8bb0b4fdcc6dff0b0df5ff4dcd18c9",
    "reopened_report.json": "281a2f62bacfb6cd2806075dec003a64a4750672d121700e4090f2cd63a62e72",
}

# The first E1 uses these reviewed scientific, C0 and source identities.
SCIENCE_PIN = "4dd00953c51d9c1af4e410ce2d6e97533c3c4da0bc862435ef2bacb30c17689a"
ATTESTATION_PIN = {
    "path": str(STUDY / "inputs/base_attestation.json"),
    "device": 13593669011864399128,
    "file_id": 9288674232944646,
    "size": 1003,
    "mtime_ns": 1796075169440043200,
    "sha256": "ce668a3d00cf061350eba074e61f6b2caca131fbdf7d37ae654c24e4d12a1f28",
}
POST_ISSUE_MANIFEST_PIN = {
    "device": 13593669011864399128,
    "file_id": 24206847998609383,
    "size": 910,
    "mtime_ns": 1796075169468181500,
    "sha256": "66b9849b6aed3f45273e12f687c09be1292d08e32cf16b59707e4effef01e1f6",
}
C0_RUN_ID = "20261130T211808Z-4b1eff"
C0_VOLUME = 13593669011864399128
C0_STUDY_DIRECTORY = 7881299348800600
C0_INPUTS_DIRECTORY = 5910974511826164
C0_ORIGINAL_LOCK = 7881299348800682
C0_IMAGE = "images/cs4.png"
C0_MATERIAL = {
    C0_IMAGE: (
        2533274791099222,
        166037,
        1794122429267394000,
        "f57a595a2ccbd01c6acc83fd64823fc641f6a3c193a2c02d220aa558e3cecf14",
    ),
    "logs/codex_work/reviews/first_e1_inputs/optim_settings.xlsx": (
        6755399441939847,
        57085,
        1796073198728726800,
        "fc965d07c756af06bf8c758ab501f09faad4296c2d586270ccb1ae858470fb25",
    ),
    "runs/cs4_first_e1_run6/optim_settings.xlsx": (
        5910974511827395,
        57085,
        1796073488342193700,
        "fc965d07c756af06bf8c758ab501f09faad4296c2d586270ccb1ae858470fb25",
    ),
    "runs/cs4_first_e1_run6/settings/bac153e8b6562b2daa8ec851f160c6d23badc8dfc21d76d8c3bd7ca1bad2223e.json": (
        4222124651564174,
        113740,
        1796073488364249800,
        "4b39a30466f0f53a64ddf72c402919b05292ab75e65efb01e938583cb50b467a",
    ),
    "runs/cs4_first_e1_run6/settings_resolved.json": (
        4222124651565113,
        113740,
        1796073488368403800,
        "4b39a30466f0f53a64ddf72c402919b05292ab75e65efb01e938583cb50b467a",
    ),
}
RELEASE_FILES = {
    "images/cs4.png": "f57a595a2ccbd01c6acc83fd64823fc641f6a3c193a2c02d220aa558e3cecf14",
    "logs/codex_work/reviews/first_e1_inputs/optim_settings.xlsx": "fc965d07c756af06bf8c758ab501f09faad4296c2d586270ccb1ae858470fb25",
    "runs/cs4_first_e1_run6/optim_settings.xlsx": "fc965d07c756af06bf8c758ab501f09faad4296c2d586270ccb1ae858470fb25",
    "runs/cs4_first_e1_run6/settings/bac153e8b6562b2daa8ec851f160c6d23badc8dfc21d76d8c3bd7ca1bad2223e.json": "4b39a30466f0f53a64ddf72c402919b05292ab75e65efb01e938583cb50b467a",
    "runs/cs4_first_e1_run6/settings_resolved.json": "4b39a30466f0f53a64ddf72c402919b05292ab75e65efb01e938583cb50b467a",
    "sketch2sim/__init__.py": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    "sketch2sim/optim/__init__.py": "5bb354b19e0ef3c1821549aef5027eea6a4972eaea2fd0101a3c34c465cd4999",
    "sketch2sim/optim/basis_check.py": "cb7b32e47c0b6dc940636cf0e13e969b985188f5cd899a76c9c8f4e9f20e1227",
    "sketch2sim/optim/capex_costing.py": "160535823d4be17480ced98f04da29158f1056ef89700b1cfa9b82e6b4bb6c23",
    "sketch2sim/optim/completion.py": "01d58bb5048983037f712a1c83abe6bde6feb7d72458dfc621edae2954583e17",
    "sketch2sim/optim/completion_exec.py": "0a6f622225c6d6c229f0ac3025f198ef3fa4f65a571769e30e904455f4e39689",
    "sketch2sim/optim/completion_run.py": "0cfa1be7dc4a7a4065e894a5052707c14f7466445d0719b3cf74a8ca96e9bf32",
    "sketch2sim/optim/constraints.py": "1b563c85ab5eb45fae4b8ebd89950667050d424850242a35c4251880964affd7",
    "sketch2sim/optim/design_basis.py": "931cd80e2b82d6352719e506c1059a082082c79291f99f5c1a65478b2840d8f3",
    "sketch2sim/optim/economics.py": "8b070c5560a09b653b9f62a786d5d9f572f30575e9108912ee91513f3c9b8736",
    "sketch2sim/optim/energy_co2e.py": "a257add3eb3404c0623550a2eb17beea86cb8922f8025edb633b5f88c7dba662",
    "sketch2sim/optim/engine/__init__.py": "158f4ecc254a2279074ddbe8095d73746926da8c7d636137e6fb028dba55441f",
    "sketch2sim/optim/engine/acquisition.py": "97d0674f1315d066bff5e23ccd772f16f5aad012a247a93dbc060fae7637191a",
    "sketch2sim/optim/engine/backbone.py": "2e007168fb536769ff954a63b43a880e40acf3d59d36b46bbfab139b4bb5c6be",
    "sketch2sim/optim/engine/config.py": "eb46dc07317232a681e0bdf19b0ec03247d78295a2dcd39f9f1072ad7295ea26",
    "sketch2sim/optim/engine/designs.py": "1948a76e6f37b77031c73a62d8bb4c715537da9693c55cd647b4637f2c1f2155",
    "sketch2sim/optim/engine/feasibility.py": "2c7a389738be814d3fddcf68d86fb5aaedb7737938642d21c1afdbfd04788753",
    "sketch2sim/optim/engine/hypervolume.py": "5555374113ddc22e86163e1eba4a85cec36e3f0a5965eca26ac247129beb31cb",
    "sketch2sim/optim/engine/loop.py": "33a5ebd7779b9f8859f1ff70e9d7de89a76ee3b88cc9ebbbf7af8c683df96423",
    "sketch2sim/optim/engine/models.py": "4ec180e5de22a98ccf431f1dcf09ca8a024ed3fd5f91e59847101d49ea7ce909",
    "sketch2sim/optim/engine/record.py": "bd833d7af800ad4bf42c8e10a12b61ce20076b067363a3336ed11f2868170880",
    "sketch2sim/optim/engine/reference.py": "59a91899a6c3fbad1d79b56c2fbcd16426fdccd530d51382f2ee0790738325a8",
    "sketch2sim/optim/engine/rows.py": "cdc7dee4d1e17dcf1c70a4fd1ed38637b22dc4c4de7addcf91fbe36c2538d82a",
    "sketch2sim/optim/engine/screening.py": "98db73ed9bd2ebe61a21c39ff0bf7cda0c2e986bcaa8ce105083c534b6673197",
    "sketch2sim/optim/engine/space.py": "a0f5a97a99544ecc896fc3d387173ac1d7c7cd5478438da24cb4c3d0cedf2186",
    "sketch2sim/optim/engine/trust_region.py": "6913b6c7e2643cfe5ea327b973ffc44fc2a8aee125acce658f4e468cc6ae7b54",
    "sketch2sim/optim/evaluator.py": "4804e297d3290d0adae82572eeb6587dc48487559ace6753fe3bdede90853583",
    "sketch2sim/optim/gate.py": "490ad82c566675e9ad81d2c07c8e1b60d25261f35ba432baf95e192744124b0e",
    "sketch2sim/optim/hysys/__init__.py": "0b27c2c59f3bdbafa38e7a5f03383cb70c44cd8a31e0ec3f776c21f5dc83d359",
    "sketch2sim/optim/hysys/com_facts.py": "6ba3d37c80b7b0dcf922489eed8c572d6a434d57fa86289658ffcc6c6783be8f",
    "sketch2sim/optim/hysys/processes.py": "3d829044d5bbdeabb07213671a519a6d90dc62a665a782f75ebde403a9a924e1",
    "sketch2sim/optim/hysys/session.py": "f3dc74f3678f29efcc51a2ab7e246aa09798ba1049ba0eef754b935569d780a8",
    "sketch2sim/optim/m2_driver.py": "8847dd193c67ae9787d6b331722c711d6ea46d6be154d978f124a00b600eb673",
    "sketch2sim/optim/m2_first_e1_attestation.py": "1608f061670f391b734acb0cc1047e651cc8851825d68c83b61a9660ed5491a4",
    "sketch2sim/optim/m2_first_e1_point.py": "b349362f95b670cbb763dab4e5d52736ec08113b6e21235c55ae1f6d4a5530e5",
    "sketch2sim/optim/m2_invocation.py": "1a12af5e0b2fe3e6d8df163e721f5f14a861a9e571bdfc2ec04e9edbb3de79b1",
    "sketch2sim/optim/m2_regression.py": "b79364567afb4ddec4bac008d71f4fd2722c5e650c14ce081c3ec6f730a58b42",
    "sketch2sim/optim/m2_run3_evidence.py": "0bcb4b3f66589c9ba93ac625c23a8c0f8caeb37f7945dace01a5b119ec7ac036",
    "sketch2sim/optim/m2_run4_evidence.py": "248b2c703b881df1cf6f91cd65726fe25713d260bd751a9119e5e95e8e02639e",
    "sketch2sim/optim/m2_run6_evidence.py": "2a3ff09c6fdc1bdf54fed4ef2395e12053f0f746c4d739129f7fcdf5d92b3d53",
    "sketch2sim/optim/metrics.py": "2550dafe069c9c6188238e704e09594ec16b2b651dc9478e0e1d2d23da611496",
    "sketch2sim/optim/metrics_engine.py": "fe5498eaa4d18b3c4ad06b924c1d023cdb7c3f9a57b7c6305bd4b2af81b1f502",
    "sketch2sim/optim/monitor.py": "247a2b1eb3992991606e9ef8a7a25761d9c91a317b49a60046aba643da2b9cc1",
    "sketch2sim/optim/opex.py": "1ff83bf9a8c4a6649593e48325f3288e81cc670b3e1e73f30556e68f155eb25c",
    "sketch2sim/optim/reactor.py": "d86d6a7bb5455046633dc81b1f4de43e7921deac5dcd234c3ef8c810c683e943",
    "sketch2sim/optim/recovery.py": "d7ad657e4e21c6a6da42fe9d025f107d5e2f9b8f3be415217a2d8a256eeed2a0",
    "sketch2sim/optim/register.py": "a28926e28c2afb2ccfa72a1449fd975fce27f343eb00ba117834326829244c2b",
    "sketch2sim/optim/run_folder.py": "42fd3ebca705d9b40d41711f857b1170119fef22f77427e631b0bd25fd329226",
    "sketch2sim/optim/search_evidence.py": "17cb2dbce03738d225b051d06d890dd5e520a5dd9084156ad86378fc3cad962c",
    "sketch2sim/optim/settings/__init__.py": "6491bb8ad981527837528510715044238689779f7aa4a53542a0f610cd15823c",
    "sketch2sim/optim/settings/capex_inputs.py": "79c2d0732b872e539a35c06b2c40413f2659f84c44bb2404992bfbbeb5efdc9e",
    "sketch2sim/optim/settings/catalogue.py": "7258778caea380a56a9dbfffcba04f09073ac93179dbeecd860eb14bff7a0d33",
    "sketch2sim/optim/settings/errors.py": "6505d5c47b19c0648048bca03d5a8c3c5782d05f2d3a471af01a0181cb8c72ac",
    "sketch2sim/optim/settings/loader.py": "a09798564dc64518d263602984be7df41c75c64115cbe1685f96298d8fc39fbf",
    "sketch2sim/optim/settings/model.py": "4eb050c4f0d85c72ca5e8c1efbe40359a721dbb337639b811dca5cb7a1e6b022",
    "sketch2sim/optim/settings/workbook.py": "e869f57f1a825052b85f852ad0c0be82f0ef55a6a7c8c48d83ae973af32dd164",
    "sketch2sim/optim/sizing.py": "9b376306cd028bd869371db62b848031cfb4e52a1ac4ac69c08831ebf62f4389",
    "sketch2sim/optim/spec_manifest.py": "6215ce9f8ce722360715af657f5ead840a309d2ae5b4e70afdaf565d8653afec",
    "sketch2sim/optim/specification.py": "a67dd3b2f825790b05eefc2f0f71af82b3390cc7d8eef04fa1bef9250008f2ef",
    "sketch2sim/optim/specification_exec.py": "7e6d696ddc8b3b7981b1cc0afa8c6349792f763258a7e59b689d5bbf9f08a776",
    "sketch2sim/optim/variables.py": "87c4aa5ce5d3581c77949151fef75378b609afaf3feae3840ff765ef776f26cc",
    "tests/optim/fixtures/cs4_inputs/variables.json": "ac93132f82311a40a10898d4f34acf55bf59e460f9ee4a599402ee6c44cbd064",
}
CANONICAL_SETTINGS = (
    "runs/cs4_first_e1_run6/settings/"
    "bac153e8b6562b2daa8ec851f160c6d23badc8dfc21d76d8c3bd7ca1bad2223e.json"
)
RELEASE_SETTINGS_PATH = CANONICAL_SETTINGS

# The three completion sources are also read by path by the inherited D1 planner.
# All local module imports execute only here. A release needs every source and
# immutable C0 input, even when a negative first-E1 evaluation skips that branch.
RELEASE_MODULES = (
    "basis_check capex_costing constraints design_basis economics energy_co2e "
    "engine.acquisition engine.backbone engine.config engine.designs engine.feasibility "
    "engine.hypervolume engine.loop engine.models engine.record engine.reference "
    "engine.rows engine.screening engine.space engine.trust_region evaluator gate "
    "hysys.com_facts hysys.processes hysys.session m2_driver m2_first_e1_attestation "
    "m2_first_e1_point m2_invocation m2_regression m2_run3_evidence m2_run4_evidence "
    "m2_run6_evidence metrics metrics_engine monitor opex reactor recovery register "
    "run_folder search_evidence settings.capex_inputs settings.catalogue settings.errors "
    "settings.loader settings.model settings.workbook sizing spec_manifest specification "
    "specification_exec variables completion completion_exec completion_run"
).split()
RELEASE_SOURCE_PATHS = {
    "sketch2sim/__init__.py",
    "sketch2sim/optim/__init__.py",
    *(f"sketch2sim/optim/{p}/__init__.py" for p in ("hysys", "settings", "engine")),
    *("sketch2sim/optim/" + name.replace(".", "/") + ".py" for name in RELEASE_MODULES),
}

STAGES = {
    "preflight": 155,
    "historical": 120,
    "qualify": 120,
    "arm": 155,
    "live": 7654,
    "closeout": 155,
}
LIVE_BILL = {
    "three_start_prefixes": 1686,
    "failed_start_extension": 1358,
    "three_quits": 2082,
    "five_opens": 600,
    "six_solve_reads": 360,
    "two_timeout_aftermaths": 1088,
    "two_exceptional_censuses": 240,
    "local_custody_and_accounting": 240,
}
MARGIN = 200
MAIN_LIMIT = sum(STAGES.values()) + MARGIN
KILL, CENSUS, REPORT = 120, 120, 10
TOTAL = MAIN_LIMIT + KILL + CENSUS + REPORT
UNCERTAIN = 29
REFUSED = 28
assert sum(LIVE_BILL.values()) == STAGES["live"] and (MAIN_LIMIT, TOTAL) == (8559, 8809)


class HostError(RuntimeError):
    pass


class Deadline(HostError):
    def __init__(self, cutoff):
        super().__init__(f"Host deadline {cutoff} expired")
        self.cutoff = cutoff


class JobClosureDeadline(TimeoutError):
    """The job was not observed empty before the original absolute cutoff."""

    def __init__(self, cutoff: float, last_active: int | None) -> None:
        super().__init__("Private job closure was not observed before its deadline")
        self.cutoff = cutoff
        self.last_active = last_active


def wait_for_job_empty(
    active_process_count: Callable[[], int],
    deadline: float,
    *,
    clock: Callable[[], float] = time.monotonic,
    sleep: Callable[[float], None] = time.sleep,
) -> None:
    """Observe a timely zero from the same owned job. Keep accounting errors intact."""
    if isinstance(deadline, bool) or not math.isfinite(deadline):
        raise ValueError("The absolute job deadline must be finite")

    last_active = None
    while clock() < deadline:
        count = active_process_count()
        if clock() >= deadline:
            break
        if type(count) is not int or not 0 <= count <= 0xFFFFFFFF:
            raise ValueError("Invalid Windows job active process count")
        if count == 0:
            return
        last_active = count

        # The kernel query uses part of this same budget. Never restart the
        # timeout for another poll or accept a result after an oversleep.
        remaining = deadline - clock()
        if remaining <= 0:
            break
        sleep(min(0.025, remaining))

    raise JobClosureDeadline(deadline, last_active)


class JobAccountingDeadline(Deadline):
    def __init__(self, cutoff, last_active):
        super().__init__(cutoff)
        self.last_active = last_active
        self.args = (
            f"Private job closure deadline {cutoff}; last timely active count {last_active}",
        )


class JobQueryError(HostError):
    def __init__(self, cutoff, native_code):
        super().__init__(
            f"Private job accounting failed with Windows code {native_code}"
        )
        self.cutoff = cutoff
        self.native_code = native_code


def check_job_empty(job, end):
    try:
        wait_for_job_empty(job.active, end)
    except JobClosureDeadline as error:
        note_cause("job_closure_deadline")
        if trace is not None and not trace.registered:
            trace.observed_type = "JobAccountingDeadline"
            if error.last_active is not None and trace.check == "census.job":
                trace.emit(
                    f"E1A3|last_active|census.job|{error.last_active}\n".encode("ascii")
                )
        raise JobAccountingDeadline(error.cutoff, error.last_active) from error
    except OSError as error:
        remember_native_error(error)
        code = getattr(error, "winerror", None) or error.errno or 0
        note_cause("job_query_error", code)
        raise JobQueryError(min(time.monotonic(), end), code) from error


def require(ok, reason):
    if not ok:
        raise HostError(reason)


def finite(value):
    return type(value) in (float, int) and math.isfinite(value)


def before(end, clock=time.monotonic):
    if not finite(end) or clock() >= end:
        raise Deadline(end)


def canonical(obj):
    return (
        json.dumps(
            obj,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
            ensure_ascii=True,
        )
        + "\n"
    ).encode("ascii")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def strict(raw, *, registered_event=False):
    def unique(items):
        value = dict(items)
        require(len(items) == len(value), "Duplicate JSON member")
        if registered_event:
            # PowerShell member access is case-insensitive. Signed field names
            # are ASCII, including the envelope, timestamps and result status.
            fold_ascii = str.maketrans(
                "ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz"
            )
            require(
                len({key.translate(fold_ascii) for key in value}) == len(value),
                "Ambiguous registered JSON member",
            )
        return value

    def invalid(_):
        raise HostError("Nonfinite JSON member")

    if registered_event:

        def finite_float(token):
            number = float(token)
            require(math.isfinite(number), "Nonfinite registered JSON number")
            return number

        return json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=unique,
            parse_constant=invalid,
            parse_float=finite_float,
        )
    return json.loads(raw, object_pairs_hook=unique, parse_constant=invalid)


def same(left, right):
    return canonical(left) == canonical(right)


def hexpin(value):
    return type(value) is str and re.fullmatch(r"[a-f0-9]{64}", value) is not None


@functools.lru_cache(maxsize=1)
def prior():
    raw = R6.read_bytes()
    require(sha(raw) == R6_SHA, "The registered Run 6 host changed")
    module = types.ModuleType("_first_e1_frozen_r6")
    module.__file__ = str(R6)
    exec(compile(raw, str(R6), "exec"), module.__dict__)
    return module


def io():
    return prior().files()


def shared():
    return prior().frozen()


HISTORICAL_NAMES = {
    "batch": (
        "activation_go.json",
        "activation_ready.json",
        "child_claim.json",
        "closeout.json",
        "consumed_sources.json",
        "host_finish.json",
        "measurement.json",
        "owner_commit_58997474_4537deaad0b0a2179292eeb5993e6cc1b4c6a7d9424d873e222cedca80170fbc.receipt",
        "owner_exit.json",
        "postflight_started.json",
        "preflight.json",
        "producer_report.json",
        "publication_observation.json",
        "registration.json",
        "reopened_report.json",
        "returned_baseline.json",
        "returned_close_producer.json",
        "returned_close_reopened.json",
        "returned_d0_recheck.json",
        "returned_hot.json",
        "returned_open_producer.json",
        "returned_open_reopened.json",
        "returned_persistence_copy.json",
        "returned_producer.json",
        "returned_producer_c31.json",
        "returned_producer_endpoint.json",
        "returned_producer_evidence.json",
        "returned_quit.json",
        "returned_reopen_c31.json",
        "returned_reopen_controls.json",
        "returned_reopen_endpoint.json",
        "returned_reopen_evidence.json",
        "returned_reopened.json",
        "returned_return.json",
        "returned_startup.json",
        "run6.jsonl",
        "stage_baseline.json",
        "stage_close_producer.json",
        "stage_close_reopened.json",
        "stage_d0_recheck.json",
        "stage_hot.json",
        "stage_open_producer.json",
        "stage_open_reopened.json",
        "stage_persistence_copy.json",
        "stage_producer.json",
        "stage_producer_c31.json",
        "stage_producer_endpoint.json",
        "stage_producer_evidence.json",
        "stage_quit.json",
        "stage_reopen_c31.json",
        "stage_reopen_controls.json",
        "stage_reopen_endpoint.json",
        "stage_reopen_evidence.json",
        "stage_reopened.json",
        "stage_return.json",
        "stage_startup.json",
        "stderr.txt",
        "stdout.txt",
        "verified_closeout.json",
    ),
    "reservation": (
        "d0_copy.hsc",
        "persistence",
        "probe16_reference.json",
        "registered_sources",
    ),
}

DIAGNOSTIC_CHECKS = {
    "bootstrap",
    "runtime",
    "release",
    "marker.old",
    "marker.project",
    "legacy.claim",
    "legacy.reservation",
    "history.controls",
    "history.ticket",
    "history.diagnosis",
    "attempt.claim",
    "attempt.reservation",
    "attempt.ticket",
    "power",
    "census",
    "census.tasklist",
    "census.job",
    "census.entries",
    "census.compare",
    "study.manifest",
    "study.attestation",
    "study.identity",
    "study.directory",
    "study.inputs",
    "study.lock",
    "study.invocation",
    "study.unspent",
    "reservation.create",
    "batch.create",
    "claim.publish",
    "archive",
    "registered",
    "clock",
    "private.pipe",
    "owner.identity",
    "supervisor.identity",
}
DIAGNOSTIC_CAUSES = {
    "none",
    "refused",
    "missing",
    "sharing",
    "denied",
    "digest",
    "deadline",
    "malformed",
    "io",
    "unexpected",
    "ac_off_or_unknown",
    "live_process",
    "unreadable_threads",
    "disagreement",
    "tasklist_error",
    "aliased",
    "exists",
    "invalid_ticket",
    "native_error",
    "invalid_listing",
    "job_closure_deadline",
    "job_query_error",
}
DIAGNOSTIC_ERRORS = {
    "none",
    "HostError",
    "OSError",
    "PermissionError",
    "FileNotFoundError",
    "FileExistsError",
    "ValueError",
    "Deadline",
    "RuntimeError",
    "Exception",
    "TimeoutExpired",
    "JobAccountingDeadline",
    "JobQueryError",
}
trace = None


def diagnostic_frame(kind, check, cause="none", error_type="none", code=0):
    file_check = type(check) is str and re.fullmatch(
        r"material\.(?:runtime|historical|planner|batch|reservation|output|release|attestation)\.(?:0|[1-9][0-9]{0,2})",
        check,
    )
    require(
        kind in ("begin", "failed")
        and (check in DIAGNOSTIC_CHECKS or file_check)
        and cause in DIAGNOSTIC_CAUSES
        and error_type in DIAGNOSTIC_ERRORS
        and type(code) is int
        and 0 <= code <= 2147483647
        and (
            (kind == "begin" and cause == error_type == "none" and code == 0)
            or (kind == "failed" and cause != "none" and error_type != "none")
        ),
        "Invalid bounded diagnostic fields",
    )
    return f"E1A3|{kind}|{check}|{cause}|{error_type}|{code}\n".encode("ascii")


class PreflightTrace:
    def __init__(self, stream):
        self.stream, self.check = stream, "bootstrap"
        self.cause, self.native_code, self.observed_type = None, 0, None
        self.registered = False

    def emit(self, data):
        try:
            self.stream.write(data)
            self.stream.flush()
        except (OSError, ValueError):
            pass  # The independent owner reports a lost witness. Preserve the actual exit.

    def begin(self, check):
        if self.registered:
            return
        self.registered = check == "registered"
        self.check, self.cause, self.native_code, self.observed_type = (
            check,
            None,
            0,
            None,
        )
        self.emit(diagnostic_frame("begin", check))

    def failed(self, error):
        if self.registered:
            return  # Subsequent failures belong to the causally registered protocol.
        label = self.observed_type or type(error).__name__
        if label not in DIAGNOSTIC_ERRORS:
            label = "Exception"
        code = (
            self.native_code
            or getattr(error, "winerror", None)
            or getattr(error, "errno", None)
            or 0
        )
        code = code if type(code) is int and 0 <= code <= 2147483647 else 0
        # Exception messages can contain native output, paths or tokens. Select
        # only known reasons; never print or serialize the original text.
        detail = str(error).lower()
        cause = self.cause
        if not cause:
            if isinstance(error, (Deadline, subprocess.TimeoutExpired)):
                cause = "deadline"
            elif code in (32, 33):
                cause = "sharing"
            elif isinstance(error, FileNotFoundError):
                cause = "missing"
            elif isinstance(error, FileExistsError):
                cause = "exists"
            elif isinstance(error, PermissionError):
                cause = "denied"
            elif self.check == "attempt.ticket":
                cause = "invalid_ticket"
            elif "alias" in detail or "redirect" in detail:
                cause = "aliased"
            elif any(
                x in detail
                for x in (
                    "digest",
                    "identity",
                    "fingerprint",
                    "source differs",
                    "material release",
                    "pin",
                )
            ):
                cause = "digest"
            elif isinstance(error, OSError):
                cause = "io"
            else:
                cause = (
                    "refused"
                    if isinstance(error, (HostError, ValueError))
                    else "unexpected"
                )
        self.emit(diagnostic_frame("failed", self.check, cause, label, code))


def step(name):
    if trace is not None:
        trace.begin(name)


def note_cause(cause, code=0):
    if trace is not None:
        trace.cause = cause
        if code or not trace.native_code:
            trace.native_code = code


def remember_native_error(error):
    if trace is None:
        return
    cause = error
    for _ in range(5):
        if cause.__cause__ is None:
            break
        cause = cause.__cause__
    if trace.observed_type is None:
        trace.observed_type = type(cause).__name__
    native_code = getattr(cause, "winerror", None) or getattr(cause, "errno", None)
    if type(native_code) is int and not trace.native_code:
        trace.native_code = native_code
    if not trace.cause and isinstance(cause, (subprocess.TimeoutExpired, Deadline)):
        trace.cause = "deadline"


def precondition(name, test, cause):
    step(name)
    if not test():
        note_cause(cause)
        raise HostError("First-E1 preflight refused at " + name)


def path(value):
    return io().registration_path(value)


def write_bytes(filename, raw):
    with path(filename).open("xb") as f:
        f.write(raw)
        f.flush()
        os.fsync(f.fileno())


def publish(filename, value):
    pending = filename.with_name(filename.name + ".pending")
    write_bytes(pending, canonical(value))
    # All released hosts are Windows. rename refuses an existing final name there.
    path(pending).rename(path(filename))


def read(filename, guard=None, *, registered_event=False):
    if guard is not None:
        guard.hold(filename)
    return strict(path(filename).read_bytes(), registered_event=registered_event)


def wait_file(filename, end, child=None, clock=time.monotonic, sleep=time.sleep):
    while not path(filename).exists():
        before(end, clock)
        if child is not None and child.poll() is not None:
            require(
                path(filename).exists(), "A private child exited before its handoff"
            )
            break
        sleep(min(0.025, max(0, end - clock())))
    before(end, clock)


def end_for(stage, started, origin):
    require(
        stage in STAGES and finite(started) and finite(origin) and started >= origin,
        "Invalid host stage origin",
    )
    return min(origin + MAIN_LIMIT, started + STAGES[stage])


def emergency_bounds(origin, failure, now):
    require(
        all(finite(x) for x in (origin, failure, now)) and now >= origin,
        "Invalid outer clock",
    )
    start = min(failure, now, origin + MAIN_LIMIT)
    return (
        start + KILL - 10,
        start + KILL,
        start + KILL + CENSUS,
        min(start + KILL + CENSUS + REPORT, origin + TOTAL),
    )


def validated_audit(value):
    require(
        type(value) is dict
        and value.get("verified") is True
        and type(value.get("run")) is int
        and value["run"] == 6
        and value.get("registration_uuid") == R6_UUID
        and type(value.get("child_exit")) is int
        and value["child_exit"] == 0
        and value.get("accepted_base") is True
        and same(value.get("endpoints"), {"producer": "matched", "reopened": "matched"})
        and Path(value.get("log_dir", "")) == R6_BATCH
        and type(value.get("timing")) is dict,
        "The isolated auditor did not accept this exact Run 6 producer and reopen",
    )
    return value


def result_code(value):
    require(
        type(value) is dict
        and type(value.get("exit_code")) is int
        and 0 <= value["exit_code"] < 125
        and value["exit_code"] not in (27, UNCERTAIN, REFUSED)
        and type(value.get("purpose_met")) is bool
        and value["purpose_met"] == (value["exit_code"] == 0)
        and type(value.get("disposition")) is str
        and bool(value["disposition"]),
        "Invalid scientific exit, purpose or disposition",
    )
    canonical(value)
    return value["exit_code"]


def release(script_pin, host_pin):
    require(
        hexpin(SCIENCE_PIN)
        and script_pin == SCIENCE_PIN
        and hexpin(host_pin)
        and sha(HOST.read_bytes()) == host_pin
        and sha(DRIVER.read_bytes()) == script_pin,
        "Final host and scientific release pins are required",
    )
    p = ATTESTATION_PIN
    require(
        type(p) is dict
        and set(p) == {"path", "device", "file_id", "size", "mtime_ns", "sha256"}
        and p["path"] == str(STUDY / "inputs/base_attestation.json")
        and hexpin(p["sha256"])
        and all(
            type(p[k]) is int and p[k] > 0
            for k in ("device", "file_id", "size", "mtime_ns")
        )
        and type(POST_ISSUE_MANIFEST_PIN) is dict
        and set(POST_ISSUE_MANIFEST_PIN)
        == {"device", "file_id", "size", "mtime_ns", "sha256"}
        and hexpin(POST_ISSUE_MANIFEST_PIN["sha256"])
        and type(C0_RUN_ID) is str
        and re.fullmatch(r"[A-Za-z0-9_-]+", C0_RUN_ID)
        and set(RELEASE_FILES) == RELEASE_SOURCE_PATHS | {TEMPLATE} | set(C0_MATERIAL)
        and RELEASE_FILES.get(TEMPLATE) == TEMPLATE_SHA
        and all(RELEASE_FILES.get(k) == v[3] for k, v in C0_MATERIAL.items())
        and RELEASE_SETTINGS_PATH == CANONICAL_SETTINGS
        and RELEASE_SETTINGS_PATH in RELEASE_FILES
        and all(hexpin(v) for v in RELEASE_FILES.values()),
        "Missing first-E1 material release",
    )


def verified_claim(claim, script_pin, host_pin):
    require(
        type(claim) is dict
        and claim.get("profile") == PROFILE
        and claim.get("attempt") == ATTEMPT
        and claim.get("registration_uuid") != R6_UUID
        and str(uuid.UUID(str(claim.get("registration_uuid")), version=4))
        == claim["registration_uuid"]
        and claim.get("script_sha256") == script_pin
        and claim.get("host_sha256") == host_pin
        and claim.get("study") == str(STUDY)
        and claim.get("c0_run_id") == C0_RUN_ID
        and same(claim.get("first_e1_pin"), ATTESTATION_PIN)
        and type(claim.get("supervisor_pid")) is int
        and claim["supervisor_pid"] > 0
        and type(claim.get("supervisor_birth")) is int
        and claim["supervisor_birth"] > 0
        and claim.get("supervisor_image") == "python.exe"
        and hexpin(claim.get("handoff_sha256"))
        and hexpin(claim.get("owner_sha256"))
        and type(claim.get("owner_pid")) is int
        and claim["owner_pid"] > 0
        and type(claim.get("owner_birth")) is int
        and claim["owner_birth"] > 0
        and claim.get("owner_image") in ("powershell.exe", "pwsh.exe")
        and finite(claim.get("started_monotonic"))
        and claim.get("inclusive_limit_s") == TOTAL,
        "Wrong first-E1 registration",
    )
    batch = path(claim["log_dir"])
    require(
        batch.parent == LOG_ROOT
        and re.fullmatch(r"x2_first_e1_attempt3_[0-9]{8}T[0-9]{9}", batch.name),
        "Wrong registered first-E1 log",
    )
    return batch


def claim_record(claim):
    return sha(canonical(claim))


def event(batch, name, claim, **fields):
    data = {
        "claim_sha256": claim_record(claim),
        "registration_uuid": claim["registration_uuid"],
        **fields,
    }
    publish(batch / (name + ".json"), data)
    return data


def checked_event(batch, name, claim, guard=None):
    data = read(batch / (name + ".json"), guard, registered_event=True)
    require(
        type(data) is dict
        and type(data.get("claim_sha256")) is str
        and type(data.get("registration_uuid")) is str
        and data.get("claim_sha256") == claim_record(claim)
        and data.get("registration_uuid") == claim["registration_uuid"],
        "Foreign host handoff",
    )
    return data


class StageClock:
    def __init__(self, origin, clock=time.monotonic):
        self.origin, self.clock = origin, clock
        self.names = iter(STAGES)
        self.current = "preflight"
        self.transferred = self.started = origin
        self.cutoff = origin + STAGES["preflight"]

    def begin(self, name, started=None):
        now = self.clock()
        if now >= self.cutoff:
            raise Deadline(self.cutoff)
        require(next(self.names, None) == name, "Host stage repeated or out of order")
        if started is None:
            started = now
        require(
            self.transferred <= now and self.started <= started <= now < self.cutoff,
            "Late or invalid host stage",
        )
        self.transferred, self.started = now, started
        self.current = name
        self.cutoff = end_for(name, started, self.origin)
        before(self.cutoff, self.clock)
        return started, self.cutoff


def live_book():
    """Return the fixed per-category ceilings; ordinary G1/E1 retains each inner deadline."""
    return dict(LIVE_BILL)


class SourceLoader(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    """Execute locked reviewed project bytes, with no fallback to a local cache or other project modules."""

    def __init__(self, catalogue):
        self.catalogue = catalogue

    def find_spec(self, fullname, path=None, target=None):
        if fullname != "sketch2sim" and not fullname.startswith("sketch2sim."):
            return None
        require(fullname in self.catalogue, "Unregistered first-E1 import: " + fullname)
        source, digest, package = self.catalogue[fullname]
        return importlib.util.spec_from_loader(
            fullname, self, origin=str(source), is_package=package
        )

    def create_module(self, spec):
        return None

    def exec_module(self, module):
        source, expected, package = self.catalogue[module.__name__]
        body = source.read_bytes()
        require(sha(body) == expected, "Released source changed: " + str(source))
        module.__file__ = str(source)
        if package:
            module.__path__ = [str(source.parent)]
        exec(compile(body, str(source), "exec"), module.__dict__)


def install_sources():
    require(
        not any(k == "sketch2sim" or k.startswith("sketch2sim.") for k in sys.modules),
        "Another project module preceded the signed first-E1 sources",
    )
    catalogue = {}
    for rel, pin in RELEASE_FILES.items():
        src = Path(rel)
        if src.parts[0] == "sketch2sim" and src.suffix == ".py":
            package = src.name == "__init__.py"
            name = ".".join(src.parts[:-1] if package else src.with_suffix("").parts)
            catalogue[name] = (ROOT / src, pin, package)
    loader = SourceLoader(catalogue)
    sys.meta_path.insert(0, loader)
    return loader


def science():
    sys.modules["hysys_owner_first_e1_host"] = sys.modules[__name__]
    return prior().signed_module(DRIVER, SCIENCE_PIN, "_first_e1_registered_science")


class _Context:
    def __init__(self, claim, stack, receipt, phase, deadline, guard):
        self.registration = MappingProxyType(claim)
        self.study = STUDY
        self.batch = Path(claim["log_dir"])
        self.historical_receipt = receipt
        self.locks = stack
        self.phase = phase
        self.deadline = deadline
        self.guard = guard
        self._registered_session = None
        self._job_fault = None
        self._job_fault_lock = threading.Lock()

    def check(self, phase):
        return check_context(self, phase)


_active = None


def check_context(context, phase):
    if isinstance(context, _Context) and context._job_fault is not None:
        raise context._job_fault
    require(
        type(context) is _Context and context is _active and context.phase == phase,
        "Unregistered private first-E1 context",
    )
    parent = context.registration["supervisor_pid"]
    require(
        (phase in ("qualify", "live") and os.getppid() == parent)
        or (phase == "closeout" and os.getpid() == parent),
        "Private first-E1 worker or supervisor identity changed",
    )
    require(
        sys.modules.get("__main__") is sys.modules.get("hysys_owner_first_e1_host")
        and Path(sys.argv[0]).absolute() == HOST
        and sys.argv[1:2] == (["--supervise"] if phase == "closeout" else ["--private"])
        and same(read(CLAIM, context.guard), dict(context.registration)),
        "The live owner command, shared registration or source process differs",
    )
    if phase == "qualify":
        require(
            both_markers_absent(),
            "Historical qualification requires an absent marker",
        )
    else:
        read_marker(dict(context.registration))
        require(
            not path(context.batch / "owner_stop.json").exists(),
            "Owner ended the normal clock",
        )
    before(context.deadline)


def check_session(context, session):
    check_context(context, "live")
    require(
        session is not None and session is context._registered_session,
        "Session differs from the registered private factory",
    )
    return session


@contextlib.contextmanager
def active_context(claim, stack, receipt, phase, deadline, guard):
    global _active
    require(_active is None, "A private first-E1 context is already outstanding")
    context = _Context(claim, stack, receipt, phase, deadline, guard)
    _active = context
    try:
        check_context(context, phase)
        yield context
    finally:
        _active = None


def material(guard, script_pin, host_pin):
    """Hold the immutable inputs before the historical audit through the native closure."""
    release(script_pin, host_pin)
    r6 = prior()
    for idx, (source, pin) in enumerate(
        {
            HOST: host_pin,
            DRIVER: script_pin,
            R6: R6_SHA,
            r6.DRIVER: r6.SCIENCE_SHA,
            **r6.INTERPRETER_PINS,
        }.items()
    ):
        step(f"material.runtime.{idx}")
        guard.hold(source, digest=pin)
    for idx, (key, (src, pin)) in enumerate(r6.MATERIALS.items()):
        # The R6 auditor itself consumes its archived scientific source bytes.
        if key in r6.SCIENCE_MODULES:
            continue
        step(f"material.historical.{idx}")
        guard.hold(src, digest=pin, protected=key in r6.PROTECTED_KEYS)
    for idx, key in enumerate(r6.SCIENCE_MODULES):
        step(f"material.planner.{idx}")
        src = r6.source_archive(key)
        pin = {"planner": r6.PLANNER_SHA, "executor": r6.EXECUTOR_SHA}.get(key)
        if pin is None:
            pin = r6.MATERIALS[key][1]
        guard.hold(src, digest=pin)
    step("material.historical.999")
    guard.hold(LOG_ROOT / "x2_run6_attempt.json")
    for tag, folder in (("batch", R6_BATCH), ("reservation", r6.RESERVATION)):
        # This is one previously registered, fixed log/working directory. Never
        # enumerate the shared probes/results area or a protected oracle folder.
        step(f"material.{tag}.0")
        names = HISTORICAL_NAMES[tag]
        for item in path(folder).iterdir():
            idx = names.index(item.name) + 1 if item.name in names else 999
            step(f"material.{tag}.{idx}")
            if path(item).is_file():
                guard.hold(item)
    for idx, (name, pin) in enumerate(R6_REPORTS.items()):
        step(f"material.output.{idx}")
        guard.hold(R6_BATCH / name, digest=pin)
    for idx, name in enumerate((*r6.D1_OUTPUTS, "base.hsc"), len(R6_REPORTS)):
        step(f"material.output.{idx}")
        guard.hold(R6_OUTPUT / name, digest=R6_BASE_SHA if name == "base.hsc" else None)
    step("material.output.999")
    guard.hold(r6.RESERVATION / "persistence/reopen_check.hsc", digest=R6_BASE_SHA)
    for idx, (rel, pin) in enumerate(RELEASE_FILES.items()):
        step(f"material.release.{idx}")
        src = ROOT / rel
        require(
            ROOT in path(src).parents
            and (src.suffix.lower() in (".py", ".json", ".xlsx") or rel == C0_IMAGE)
            and src != STUDY / "run_manifest.json"
            and src not in {r6.MATERIALS[k][0] for k in r6.PROTECTED_KEYS}
            and "codex_discussion" not in src.parts
            and "results" not in src.parts,
            "Non-immutable or misplaced first-E1 released file",
        )
        if rel in C0_MATERIAL:
            fid, size, mtime, pin = C0_MATERIAL[rel]
            guard.hold(
                src,
                fingerprint={
                    "device": C0_VOLUME,
                    "file_id": fid,
                    "size": size,
                    "mtime_ns": mtime,
                    "sha256": pin,
                },
            )
        else:
            guard.hold(src, digest=pin)
    step("material.attestation.0")
    attestation = Path(ATTESTATION_PIN["path"])
    ident = guard.hold(attestation, digest=ATTESTATION_PIN["sha256"])
    require(
        same({"path": str(attestation), **ident}, ATTESTATION_PIN),
        "First-E1 attestation kernel identity differs",
    )
    return dict(guard.records)


def recheck(inputs):
    for name, known in inputs.items():
        identity = io().path_id(Path(name))
        require(
            all(known[k] == v for k, v in identity.items()),
            "Held input path changed: " + name,
        )


def archive_sources(directory, guard):
    root = path(directory / "registered_sources")
    root.mkdir()
    result = {}
    for rel, pin in RELEASE_FILES.items():
        src = ROOT / rel
        dest = root / rel
        path(dest.parent).mkdir(parents=True, exist_ok=True)
        data = path(src).read_bytes()
        require(sha(data) == pin, "First-E1 source registration changed")
        write_bytes(dest, data)
        identity = guard.hold(dest, digest=pin)
        require(
            (identity["device"], identity["file_id"])
            != (guard.records[str(src)]["device"], guard.records[str(src)]["file_id"]),
            "First-E1 material archive aliases its source",
        )
        result[rel] = identity
    for subject, original, pin in (
        ("science.py", DRIVER, SCIENCE_PIN),
        ("host.py", HOST, sha(HOST.read_bytes())),
    ):
        data = path(original).read_bytes()
        require(sha(data) == pin, "Run source changed at archival")
        write_bytes(root / subject, data)
        result[subject] = guard.hold(root / subject, digest=pin)
    return result


def check_study_unused():
    step("study.identity")
    for label, file_or_dir, expected in (
        ("study.directory", STUDY, C0_STUDY_DIRECTORY),
        ("study.inputs", STUDY / "inputs", C0_INPUTS_DIRECTORY),
        ("study.lock", STUDY / ".m2-manifest.lock", C0_ORIGINAL_LOCK),
    ):
        step(label)
        st = path(file_or_dir).stat()
        require(
            (st.st_dev, st.st_ino) == (C0_VOLUME, expected),
            "The registered C0 study, inputs or lock identity changed",
        )
    step("study.manifest")
    pinned, raw = io().file_custody(STUDY / "run_manifest.json", payload=True)
    require(
        same(pinned, POST_ISSUE_MANIFEST_PIN),
        "The prepared post-issuance C0 manifest identity or digest changed",
    )
    step("study.invocation")
    document = strict(raw)
    require(
        document.get("run_name") == STUDY.name
        and type(document.get("invocations")) is list
        and len(document["invocations"]) == 1,
        "Expected the single prepared original C0 invocation",
    )
    inv = document["invocations"][0]
    step("study.attestation")
    att = read(STUDY / "inputs/base_attestation.json")
    step("study.unspent")
    require(
        inv.get("run_id") == C0_RUN_ID
        and inv.get("base_case_id") == att["binding"]["base_case_id"]
        and not any(k in inv for k in ("ended", "m2", "search_id"))
        and not path(STUDY / "search").exists()
        and not path(STUDY / "m2_work").exists(),
        "First-E1 C0 study or empty native ledger changed",
    )


class GenerationBook:
    """Retain each authenticated Aspen kernel object and never reopen a PID for a kill."""

    def __init__(self, kernel, stack, notify):
        self.kernel, self.stack, self.notify = kernel, stack, notify
        self.generations = {}
        self.lock = threading.RLock()

    def register(self, pid, birth):
        require(
            type(pid) is int and type(birth) is int and pid > 0 and birth > 0,
            "Partial or unverified Aspen generation",
        )
        key = (pid, birth)
        with self.lock:
            if key in self.generations:
                return self.generations[key]
            require(
                len(self.generations) < 3,
                "A fourth Aspen generation is outside this evaluation",
            )
            handle = self.stack.enter_context(self.kernel.process(pid, terminate=True))
            require(
                self.kernel.identity(handle) == (pid, birth, "aspenhysys.exe"),
                "Aspen identity changed before custody",
            )
            self.generations[key] = handle
            self.notify(len(self.generations), pid, birth, handle)
            return handle

    def kill(self, pid, birth):
        with self.lock:
            handle = self.generations.get((pid, birth))
            if handle is None:
                return False
            try:
                return self.kernel.identity(handle) == (
                    pid,
                    birth,
                    "aspenhysys.exe",
                ) and self.kernel.terminate(handle)
            except (OSError, ValueError):
                return False


class ProcessTable:
    def __init__(
        self,
        base,
        owned,
        *,
        legacy_error=HostError,
        public=None,
        parent_end=math.inf,
        clock=time.monotonic,
        on_job_fault=None,
    ):
        self.on_job_fault = on_job_fault
        self.job_fault = None
        self.base, self.owned = base, owned
        self.legacy_error, self.public = legacy_error, public
        self.clock, self.parent_end = clock, parent_end
        self.bounds = threading.local()

    def listed(self):
        if self.job_fault is not None:
            raise self.job_fault
        self.bounds.cutoff = min(self.parent_end, self.clock() + 120)
        try:
            before(self.bounds.cutoff, self.clock)
            step("census.compare")
            pids = self.base.listed()
            step("census.compare")
            before(self.bounds.cutoff, self.clock)
            return pids
        except (Deadline, JobQueryError) as error:
            self.job_fault = error
            if self.on_job_fault is not None:
                self.on_job_fault(error)
            raise
        except (HostError, self.legacy_error) as error:
            remember_native_error(error)
            raise self.public.ProcessTableError(str(error)) from error

    def entries(self, pids):
        if self.job_fault is not None:
            raise self.job_fault
        end = getattr(self.bounds, "cutoff", min(self.parent_end, self.clock() + 120))
        try:
            before(end, self.clock)
            step("census.entries")
            entries = self.base.entries(pids)
            before(end, self.clock)
        except (Deadline, JobQueryError) as error:
            self.job_fault = error
            if self.on_job_fault is not None:
                self.on_job_fault(error)
            raise
        except (HostError, self.legacy_error) as error:
            remember_native_error(error)
            raise self.public.ProcessTableError(str(error)) from error
        return {
            pid: self.public.Entry(e.threads, e.started) for pid, e in entries.items()
        }

    def kill(self, pid, started):
        return self.owned is not None and self.owned.kill(pid, started)


def duplicate_to_target(kernel, target, handle, *, owner=None, supervisor=None):
    from ctypes import wintypes as w

    api = kernel.api
    duplicate = api.DuplicateHandle
    duplicate.argtypes = (
        w.HANDLE,
        w.HANDLE,
        w.HANDLE,
        ctypes.POINTER(w.HANDLE),
        w.DWORD,
        w.BOOL,
        w.DWORD,
    )
    duplicate.restype = w.BOOL
    other = api.OpenProcess(0x0040 | 0x1000, False, target)
    if not other:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        # This is the actual private supervising parent and it has remained alive while
        # a matching registration was locked. Do not publish an unverified PID alone.
        actual = kernel.identity(other)
        if owner is None:
            require(
                supervisor is not None
                and os.getppid() == target
                and actual
                == (
                    supervisor["supervisor_pid"],
                    supervisor["supervisor_birth"],
                    supervisor["supervisor_image"],
                ),
                "Supervisor changed during process handoff",
            )
        else:
            require(
                actual
                == (owner["owner_pid"], owner["owner_birth"], owner["owner_image"]),
                "Owner shell identity changed during process handoff",
            )
        remote = w.HANDLE()
        if not duplicate(
            w.HANDLE(-1), handle, other, ctypes.byref(remote), 0, False, 2
        ):
            raise ctypes.WinError(ctypes.get_last_error())
        return int(remote.value)
    finally:
        api.CloseHandle(other)


def report_job_fault(context, claim, error):
    # A first failure on the worker's native table stays fatal even if an E1
    # caller later catches it for row accounting. The supervisor uses its cutoff.
    with context._job_fault_lock:
        if context._job_fault is not None:
            raise context._job_fault
        context._job_fault = error
        observed = time.monotonic()
        if isinstance(error, JobAccountingDeadline):
            kind, count, code = "job_closure_deadline", error.last_active, None
        elif isinstance(error, JobQueryError):
            kind, count, code = "job_query_error", None, error.native_code
        else:
            kind, count, code = "census_deadline", None, None
        cut = min(context.deadline, error.cutoff + KILL + CENSUS + REPORT)
        before(cut)
        event(
            context.batch,
            "job_fault",
            claim,
            worker_pid=os.getpid(),
            kind=kind,
            cutoff=error.cutoff,
            observed=observed,
            last_active=count,
            native_code=code,
        )
        before(cut)


_FAULT_TIMESTAMP = rb"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?"
_FAULT_NULLABLE = rb"(?:null|0|[1-9][0-9]{0,9})"
_FAULT_UUID = rb"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}"
_JOB_FAULT_WIRE = re.compile(
    rb'\{"claim_sha256":"[0-9a-f]{64}","cutoff":'
    + _FAULT_TIMESTAMP
    + rb',"kind":"(?:census_deadline|job_closure_deadline|job_query_error)","last_active":'
    + _FAULT_NULLABLE
    + rb',"native_code":'
    + _FAULT_NULLABLE
    + rb',"observed":'
    + _FAULT_TIMESTAMP
    + rb',"registration_uuid":"'
    + _FAULT_UUID
    + rb'","worker_pid":[1-9][0-9]{0,9}\}\n'
)


def read_job_fault(
    batch,
    claim,
    pid,
    started,
    end,
    *,
    worker_ended=False,
    guard=None,
    observation_limit=None,
):
    """A missing or untrusted failure never certifies a later clock or a success."""
    final = batch / "job_fault.json"
    pending = batch / "job_fault.json.pending"
    if not path(final).exists():
        if worker_ended and path(pending).exists():
            raise HostError("Incomplete registered worker job-fault publication")
        return None
    try:
        with io().windows_file(path(final), 0x80000000, 1, 3, "rb") as src:
            raw = src.read(2049)
            require(
                0 < len(raw) <= 2048,
                "Private job fault exceeds its bounded record size",
            )
            if guard is not None:
                guard.hold(final, digest=sha(raw))
            item = strict(raw)
        require(
            _JOB_FAULT_WIRE.fullmatch(raw) is not None,
            "Malformed private job-fault bytes",
        )
        require(
            item.get("claim_sha256") == claim_record(claim)
            and item.get("registration_uuid") == claim["registration_uuid"],
            "Foreign private job-fault registration",
        )
        kind, cutoff, observed = item["kind"], item["cutoff"], item["observed"]
        observation_limit = (
            time.monotonic() if observation_limit is None else observation_limit
        )
        count, code = item["last_active"], item["native_code"]
        require(
            set(item)
            == {
                "registration_uuid",
                "claim_sha256",
                "worker_pid",
                "kind",
                "cutoff",
                "observed",
                "last_active",
                "native_code",
            }
            and type(item["worker_pid"]) is int
            and item["worker_pid"] == pid
            and finite(cutoff)
            and finite(observed)
            and started <= cutoff <= min(end, observed)
            and finite(observation_limit)
            and observed <= min(end, observation_limit)
            and not path(pending).exists(),
            "Untrusted private job failure",
        )
        if kind == "job_closure_deadline":
            require(
                (count is None or type(count) is int and 0 < count <= 0xFFFFFFFF)
                and code is None,
                "Invalid private job deadline evidence",
            )
        elif kind == "job_query_error":
            require(
                type(code) is int and 0 <= code <= 0x7FFFFFFF and count is None,
                "Invalid private Windows error",
            )
        else:
            require(
                kind == "census_deadline" and code is None and count is None,
                "Invalid private census timeout",
            )
    except Exception as invalid:
        raise HostError("Invalid registered worker job-fault publication") from invalid
    if kind == "job_query_error":
        error = JobQueryError(cutoff, code)
    elif kind == "job_closure_deadline":
        error = JobAccountingDeadline(cutoff, count)
    else:
        error = Deadline(cutoff)
    error.observed = observed
    return error


def enforce_job_fault(batch, claim, pid, started, end, *, worker_ended, guard):
    try:
        error = read_job_fault(
            batch, claim, pid, started, end, worker_ended=worker_ended, guard=guard
        )
    except Exception as invalid:
        # Corrupt evidence supplies no reliable later origin for emergency time.
        raise Deadline(started) from invalid
    if error is not None:
        raise error


def witnessed_worker_return(
    batch, claim, worker_pid, started, end, *, guard=None, observation_limit=None
):
    final = batch / "live_return.json"
    if not path(final).exists():
        return None
    try:
        require(
            not path(batch / "live_return.json.pending").exists(),
            "Unfinished worker return",
        )
        record = checked_event(batch, "live_return", claim, guard)
        require(
            not path(batch / "activation_go.json.pending").exists(),
            "Unfinished worker activation",
        )
        activation = checked_event(batch, "activation_go", claim, guard)
        observed = time.monotonic() if observation_limit is None else observation_limit
        require(
            type(record.get("pid")) is int
            and record["pid"] == worker_pid
            and type(activation.get("worker_pid")) is int
            and activation["worker_pid"] == worker_pid
            and finite(activation.get("observed"))
            and finite(record.get("returned"))
            and finite(observed)
            and started <= activation["observed"] <= record["returned"] < end
            and record["returned"] <= observed,
            "Unverified scientific return origin",
        )
        result_code(record.get("result"))
        return record
    except Exception as invalid:
        raise Deadline(started) from invalid


def observed_worker_transition(batch, claim, worker, started, end, guard):
    # One process observation per pass. An ended worker without either durable
    # outcome may have lost an earlier native cutoff before its first file write.
    worker_ended = worker.poll() is not None
    enforce_job_fault(
        batch, claim, worker.pid, started, end, worker_ended=worker_ended, guard=guard
    )
    record = witnessed_worker_return(
        batch, claim, worker.pid, started, end, guard=guard
    )
    if record is None and worker_ended:
        raise Deadline(started)
    return record


def owned_session_factory(context):
    from sketch2sim.optim import m2_driver
    from sketch2sim.optim.hysys import processes as public_processes
    from sketch2sim.optim.hysys.session import _dispatch_ex

    check_context(context, "live")
    claim = dict(context.registration)
    kernel = shared().WindowsKernel()

    def notify(index, pid, birth, h):
        remote = duplicate_to_target(
            kernel, claim["supervisor_pid"], h, supervisor=claim
        )
        outer = duplicate_to_target(kernel, claim["owner_pid"], h, owner=claim)
        event(
            context.batch,
            f"generation_{index}",
            claim,
            sequence=index,
            pid=pid,
            started=birth,
            supervisor_handle=remote,
            owner_handle=outer,
        )

    book = GenerationBook(kernel, context.locks, notify)
    native = shared().Run5ProcessTable(
        timeout_s=20, kernel=kernel, listing=lambda: private_listing(context.deadline)
    )
    table = ProcessTable(
        native,
        book,
        legacy_error=shared().native_bindings().processes.ProcessTableError,
        public=public_processes,
        parent_end=context.deadline,
        on_job_fault=lambda error: report_job_fault(context, claim, error),
    )
    made = False
    release_count = 0

    class RegisteredSession(m2_driver.M2Session):
        def release(self):
            nonlocal release_count
            release_count += 1
            require(release_count <= 3, "First E1 exceeded three release attempts")
            self._log(
                "solve_release_attempt",
                sequence=release_count,
                pid=self.own_pid,
                started=self.own_started,
            )
            return super().release()

        def _observe_start(self):
            new = super()._observe_start()
            if self.own_pid is not None:
                try:
                    book.register(self.own_pid, self.own_started)
                except BaseException:
                    self.own_pid = self.own_started = None
                    self._start_refusal = (
                        "Could not retain the exact activated process object"
                    )
                    raise
            return new

    journal = context.locks.enter_context(
        path(context.batch / "session.jsonl").open("xb")
    )
    mutex = threading.Lock()

    def make_session(*, base, copy_path, log=None):
        nonlocal made
        check_context(context, "live")
        require(
            not made
            and base.path == R6_OUTPUT / "base.hsc"
            and base.sha256 == R6_BASE_SHA
            and type(base.size) is int
            and base.size == 717733
            and STUDY in path(copy_path).parents,
            "Session requires the one registered source, working copy and evaluation",
        )
        made = True

        def record(name, fields):
            with mutex:
                journal.write(
                    canonical(
                        {
                            "claim_sha256": claim_record(claim),
                            "event": name,
                            "monotonic": time.monotonic(),
                            "fields": fields,
                        }
                    )
                )
                journal.flush()
            if log is not None:
                log(name, fields)

        session = RegisteredSession(
            table,
            session_intent_log(book, claim, context.batch, _dispatch_ex),
            base=base,
            copy_path=copy_path,
            visible_seconds=10,
            visible=False,
            log=record,
            pid_wait_s=10,
            quit_wait_s=90,
            kill_wait_s=30,
            poll_s=2,
            start_timeout_s=300,
            open_timeout_s=120,
        )
        context._registered_session = session
        return session

    return make_session


class SupervisorGenerations:
    def __init__(self, kernel, batch, claim, guard, stack):
        self.kernel, self.batch, self.claim = kernel, batch, claim
        self.guard, self.stack = guard, stack
        self.handles = {}

    def collect(self):
        for i in range(1, 4):
            filename = self.batch / f"generation_{i}.json"
            if not path(filename).exists():
                break
            record = checked_event(
                self.batch, f"generation_{i}", self.claim, self.guard
            )
            pid, birth, handle = (
                record[k] for k in ("pid", "started", "supervisor_handle")
            )
            require(
                record.get("sequence") == i
                and all(type(x) is int and x > 0 for x in (pid, birth, handle)),
                "Invalid generation registration",
            )
            if i in self.handles:
                require(
                    self.handles[i] == (pid, birth, handle),
                    "Conflicting Aspen generation handoff",
                )
                continue
            require(
                self.kernel.identity(handle) == (pid, birth, "aspenhysys.exe")
                and all(
                    (pid, birth) != values[:2] and handle != values[2]
                    for values in self.handles.values()
                ),
                "Wrong duplicated Aspen process object",
            )
            self.handles[i] = (pid, birth, handle)
            self.stack.callback(self.kernel.api.CloseHandle, handle)

    def stopped(self):
        self.collect()
        return all(
            self.kernel.api.WaitForSingleObject(h, 0) == 0
            for _, _, h in self.handles.values()
        )

    def end_owned(self, deadline):
        self.collect()
        for pid, birth, h in self.handles.values():
            before(deadline)
            require(
                self.kernel.identity(h) == (pid, birth, "aspenhysys.exe"),
                "Unproved generation handle",
            )
            if self.kernel.api.WaitForSingleObject(h, 0) == 258:
                self.kernel.terminate(h)
            left = max(0, math.floor((deadline - time.monotonic()) * 1000))
            require(
                self.kernel.api.WaitForSingleObject(h, left) == 0,
                "Unverified generation shutdown",
            )
            before(deadline)


def consumed_history(guard):
    """Hold the two exact closed predecessor records through each use."""
    for label, source, pin in (
        ("history.ticket", PREVIOUS_TICKET, PREVIOUS_TICKET_SHA),
        ("history.diagnosis", PREVIOUS_DIAGNOSIS, PREVIOUS_DIAGNOSIS_SHA),
    ):
        step(label)
        guard.hold(source, digest=pin)


def previous_controls_absent():
    for source in (
        PREVIOUS_CLAIM,
        PREVIOUS_CLAIM.with_suffix(".json.pending"),
        PREVIOUS_RESERVATION,
        PREVIOUS_TICKET.with_suffix(".json.pending"),
        PREVIOUS_DIAGNOSIS.with_suffix(".json.pending"),
    ):
        try:
            path(source).lstat()
        except FileNotFoundError:
            continue
        return False
    # Path.glob suppresses enumeration errors on Windows. Read only the exact
    # registered parent's entry names. An unreadable namespace cannot be clear.
    pending = re.compile(
        "(?:"
        + "|".join(re.escape(s.name) for s in (PREVIOUS_TICKET, PREVIOUS_DIAGNOSIS))
        + r")\.[0-9a-f]{32}\.pending",
        re.ASCII | re.IGNORECASE,
    )
    dated = re.compile(
        r"x2_first_e1_(?:attempt2_)?[0-9]{8}T[0-9]{9}", re.ASCII | re.IGNORECASE
    )
    with os.scandir(path(LOG_ROOT)) as entries:
        for item in entries:
            if dated.fullmatch(item.name) or pending.fullmatch(item.name):
                return False
    return True


def legacy_absent():
    for source in (
        LEGACY_CLAIM,
        LEGACY_CLAIM.with_suffix(".json.pending"),
        LEGACY_RESERVATION,
    ):
        try:
            source.lstat()
        except FileNotFoundError:
            continue
        return False
    return previous_controls_absent()


def checked_census(deadline):
    step("census")
    before(deadline)
    native = shared().Run5ProcessTable(
        timeout_s=min(20, deadline - time.monotonic()),
        listing=lambda: private_listing(deadline),
    )
    process_api = shared().native_bindings().processes
    table = ProcessTable(
        native,
        None,
        legacy_error=process_api.ProcessTableError,
        public=process_api,
        parent_end=deadline,
    )
    census = process_api.census(table)
    if table.job_fault is not None:
        raise table.job_fault
    after = {
        "running": sorted(census.running),
        "ended": sorted(census.ended),
        "unreadable": sorted(census.unreadable),
        "error": census.error,
        "may_start": census.may_start,
    }
    before(deadline)
    if not io().clear_census(after):
        # The measured native observations are already available. Do not issue
        # another census or echo a command's untrusted text or process list.
        if after["running"]:
            note_cause("live_process")
        elif after["unreadable"]:
            note_cause("unreadable_threads")
        elif trace is None or not trace.cause:
            reason = (after["error"] or "").lower()
            if "disagree" in reason:
                note_cause("disagreement")
            elif any(
                text in reason
                for text in ("malformed", "duplicate", "omits", "tasklist")
            ):
                note_cause("invalid_listing")
            else:
                note_cause("native_error")
        raise HostError("The host census does not authorize an empty Aspen session")
    return after


def private_python(arguments, **kwargs):
    return subprocess.Popen(
        [str(INTERPRETER), "-I", "-B", "-X", "utf8", *arguments],
        executable=str(BASE_PYTHON),
        cwd=ROOT,
        env=shared().venv_launch_environment(),
        creationflags=subprocess.CREATE_NO_WINDOW,
        **kwargs,
    )


class AuditJob:
    """A Windows job contains only the read-only historical auditor and any descendants."""

    def __init__(self):
        from ctypes import wintypes as w

        self.api = ctypes.WinDLL("kernel32", use_last_error=True)
        for name, result, args in (
            ("CreateJobObjectW", w.HANDLE, (ctypes.c_void_p, w.LPCWSTR)),
            ("AssignProcessToJobObject", w.BOOL, (w.HANDLE, w.HANDLE)),
            (
                "SetInformationJobObject",
                w.BOOL,
                (w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD),
            ),
            ("TerminateJobObject", w.BOOL, (w.HANDLE, w.UINT)),
            (
                "QueryInformationJobObject",
                w.BOOL,
                (w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD, ctypes.c_void_p),
            ),
            ("CloseHandle", w.BOOL, (w.HANDLE,)),
        ):
            member = getattr(self.api, name)
            member.restype, member.argtypes = result, tuple(args)
        self.job = self.api.CreateJobObjectW(None, None)
        if not self.job:
            raise ctypes.WinError(ctypes.get_last_error())

        class Limits(ctypes.Structure):
            _fields_ = [
                ("process_time", ctypes.c_int64),
                ("job_time", ctypes.c_int64),
                ("flags", w.DWORD),
                ("min_working", ctypes.c_size_t),
                ("max_working", ctypes.c_size_t),
                ("active", w.DWORD),
                ("affinity", ctypes.c_size_t),
                ("priority", w.DWORD),
                ("scheduling", w.DWORD),
            ]

        class Extended(ctypes.Structure):
            _fields_ = [
                ("basic", Limits),
                ("io", ctypes.c_uint64 * 6),
                ("memory", ctypes.c_size_t * 4),
            ]

        config = Extended()
        config.basic.flags = (
            0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE; auditor family only.
        )
        if not self.api.SetInformationJobObject(
            self.job, 9, ctypes.byref(config), ctypes.sizeof(config)
        ):
            failure_code = ctypes.get_last_error()
            self.close()
            raise ctypes.WinError(failure_code)

    def assign(self, child):
        if not self.api.AssignProcessToJobObject(self.job, int(child._handle)):
            raise ctypes.WinError(ctypes.get_last_error())

    def active(self):
        class Accounting(ctypes.Structure):
            _fields_ = [
                (n, ctypes.c_longlong)
                for n in ("user", "system", "period_user", "period_system")
            ] + [
                (n, ctypes.c_uint32)
                for n in ("faults", "total", "active", "terminated")
            ]

        value = Accounting()
        if not self.api.QueryInformationJobObject(
            self.job, 1, ctypes.byref(value), ctypes.sizeof(value), None
        ):
            raise ctypes.WinError(ctypes.get_last_error())
        return value.active

    def kill(self):
        if not self.api.TerminateJobObject(self.job, 3):
            raise ctypes.WinError(ctypes.get_last_error())

    def close(self):
        self.api.CloseHandle(self.job)


# Each independent tasklist is a child of a gated, kill-on-close private job, separate
# from the native worker. An interrupted census cannot orphan a private command, and
# the job never contains an Aspen process. Its Python bootstrap and tasklist share 20 s.
LIST_BOOT = (
    "import os,subprocess,sys; "
    "sys.stdin.buffer.readline()==b'list\\n' or sys.exit(28); "
    "p=subprocess.run([os.path.join(os.environ['SystemRoot'],'System32','tasklist.exe'),'/FO','CSV','/NH'],"
    "stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,check=False,"
    "creationflags=subprocess.CREATE_NO_WINDOW); sys.stdout.buffer.write(p.stdout) if p.returncode==0 else None; sys.exit(p.returncode)"
)


def private_listing(parent_end):
    end = min(parent_end, time.monotonic() + 20)
    before(end)
    step("census.job")
    job = AuditJob()
    helper = None
    try:
        step("census.tasklist")
        helper = private_python(
            ["-c", LIST_BOOT],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        before(end)
        step("census.job")
        job.assign(helper)
        step("census.tasklist")
        try:
            raw, _ = helper.communicate(
                b"list\n", timeout=max(0, end - time.monotonic())
            )
        except subprocess.TimeoutExpired as error:
            note_cause("deadline")
            raise Deadline(end) from error
        before(end)
        if helper.returncode:
            note_cause("tasklist_error", helper.returncode)
            raise HostError("Native listing helper refused")
        step("census.job")
        check_job_empty(job, end)
        step("census.compare")
        return os.fsdecode(raw) if raw.isascii() else raw.decode("oem")
    except Exception as error:
        remember_native_error(error)
        raise
    finally:
        # Preserve the primary failure. The retained wrapper and its private
        # job have separate handles, including when assignment never succeeded.
        primary = sys.exc_info()[1]
        failures = []
        try:
            try:
                helper_running = helper is not None and helper.poll() is None
            except Exception as cleanup_error:
                failures.append(cleanup_error)
                helper_running = helper is not None
            if helper_running:
                try:
                    if job.active():
                        job.kill()
                except Exception as cleanup_error:
                    failures.append(cleanup_error)
                try:
                    helper.kill()
                    helper.wait(timeout=max(0, end - time.monotonic()))
                except Exception as cleanup_error:
                    failures.append(cleanup_error)
        finally:
            try:
                job.close()
            except Exception as cleanup_error:
                failures.append(cleanup_error)
        if failures:
            if primary is None:
                raise failures[0]
            primary.add_note(
                "One or more owned private census cleanup operations failed"
            )


# Wait for assignment to the private read-only job before running the originally
# signed entry. Its only selector is --audit. No native session can be selected.
AUDITOR_BOOT = (
    "import sys,runpy; "
    "sys.stdin.buffer.readline()==b'audit\\n' or sys.exit(28); "
    "sys.argv=[sys.argv[1],'--audit']; runpy.run_path(sys.argv[0],run_name='__main__')"
)


def historical(batch, claim, resources, end):
    require(
        both_markers_absent(),
        "The original Run 6 audit requires an absent common marker",
    )
    job = resources.audit_job = AuditJob()
    output = resources.stack.enter_context(
        path(batch / "historical_stdout.txt").open("xb")
    )
    error = resources.stack.enter_context(
        path(batch / "historical_stderr.txt").open("xb")
    )
    auditor = resources.auditor = private_python(
        ["-c", AUDITOR_BOOT, str(R6)],
        stdin=subprocess.PIPE,
        stdout=output,
        stderr=error,
    )
    before(end)
    job.assign(auditor)
    require(both_markers_absent(), "A marker appeared before the historical audit")
    auditor.stdin.write(b"audit\n")
    auditor.stdin.close()
    code = auditor.wait(timeout=max(0, end - time.monotonic()))
    before(end)
    require(code == 0, "Historical auditor returned a nonzero exit")
    check_job_empty(job, end)
    output.close()
    error.close()
    body = path(batch / "historical_stdout.txt").read_bytes()
    result = validated_audit(strict(body))
    require(
        both_markers_absent(),
        "The common marker appeared during the historical audit",
    )
    value = event(
        batch,
        "historical",
        claim,
        result=result,
        stdout_sha256=sha(body),
        actual_exit=code,
        auditor_pid=auditor.pid,
        observed_monotonic=time.monotonic(),
        r6_host_sha256=R6_SHA,
    )
    before(end)
    return value


def phase_event(clock, name, batch, claim, started=None):
    start, end = clock.begin(name, started)
    event(
        batch,
        "phase_" + name,
        claim,
        phase=name,
        started=start,
        transferred=clock.transferred,
        end=end,
    )
    before(end)
    return end


def phase_record(batch, name, claim, guard=None):
    d = checked_event(batch, "phase_" + name, claim, guard)
    require(
        d.get("phase") == name
        and d.get("end") == end_for(name, d["started"], claim["started_monotonic"]),
        "Wrong private phase clock",
    )
    return d


def project_marker_absent():
    try:
        PROJECT_MARKER.lstat()
    except FileNotFoundError:
        return True
    return False


def both_markers_absent():
    return legacy_absent() and project_marker_absent() and io().original_marker_absent()


def read_marker(claim):
    require(
        legacy_absent() and project_marker_absent(),
        "A separate attempt or project-side HYSYS marker exists",
    )
    with io().windows_file(MARKER, 0x80000000, 7, 3, "rb") as source:
        require(
            source.read() == canonical(claim),
            "The original marker belongs to a different run",
        )


def make_marker(claim, resources):
    require(both_markers_absent(), "A HYSYS marker already exists")
    marker = resources.marker = resources.stack.enter_context(
        io().windows_file(MARKER, 0xC0010000, 1, 1, "w+b")
    )
    marker.write(canonical(claim))
    marker.flush()
    os.fsync(marker.fileno())
    marker.seek(0)
    require(
        marker.read() == canonical(claim),
        "The new marker differs from the registration",
    )
    st = os.fstat(marker.fileno())
    resources.marker_id = f"{st.st_dev:016x}:{st.st_ino:032x}"
    return resources.marker_id


def armed_release(
    claim,
    resources,
    check_power,
    census,
    retained,
    check_study,
    authorize,
    deadline,
    clock=time.monotonic,
):
    require(
        resources.marker is not None, "Only an exclusive registration may arm first E1"
    )
    before(deadline, clock)
    require(check_power(), "Connect the charger before first E1")
    now = census(deadline)
    require(io().clear_census(now), "Fresh native census refused first E1")
    retained()
    check_study()
    before(deadline, clock)
    require(
        legacy_absent() and project_marker_absent(),
        "A separate attempt or project-side marker appeared during arming",
    )
    authorize(now)
    before(deadline, clock)


def session_intent_log(book, claim, batch, dispatch):
    def send(prog):
        require(
            legacy_absent() and project_marker_absent(),
            "A separate attempt or project-side marker forbids activation",
        )
        require(
            not path(batch / "owner_stop.json").exists(), "Owner ended the normal clock"
        )
        ordinal = len(book.generations) + 1
        require(ordinal <= 3, "Fourth native activation refused")
        event(batch, f"activation_intent_{ordinal}", claim, sequence=ordinal)
        return dispatch(prog)

    return send


def worker(origin, script_pin, host_pin, token):
    shared().verify_venv_runtime()
    release(script_pin, host_pin)
    pre_end = end_for("preflight", origin, origin)
    before(pre_end)
    with contextlib.ExitStack() as stack:
        guard = io().HeldEvidence(stack)
        claim = read(CLAIM, guard)
        batch = verified_claim(claim, script_pin, host_pin)
        ticket_for_claim(claim, guard)
        require(
            claim["started_monotonic"] == origin
            and os.getppid() == claim["supervisor_pid"]
            and hexpin(token)
            and sha(token.encode("ascii")) == claim["handoff_sha256"]
            and same(read(batch / "registration.json", guard), claim),
            "Private worker requires its own live parent and authenticated pipe",
        )
        material(guard, script_pin, host_pin)
        install_sources()
        scientific = science()
        require(
            both_markers_absent(),
            "Native first-E1 worker was prepared after a marker",
        )
        event(
            batch,
            "worker_ready",
            claim,
            pid=os.getpid(),
            parent=os.getppid(),
            observed=time.monotonic(),
        )
        before(pre_end)
        max_qualification = origin + sum(
            STAGES[n] for n in ("preflight", "historical", "qualify")
        )
        wait_file(batch / "phase_qualify.json", max_qualification)
        qualify_end = phase_record(batch, "qualify", claim, guard)["end"]
        hist = checked_event(batch, "historical", claim, guard)
        require(
            hist.get("actual_exit") == 0
            and hist.get("r6_host_sha256") == R6_SHA
            and hist.get("stdout_sha256")
            == sha((batch / "historical_stdout.txt").read_bytes())
            and both_markers_absent(),
            "Historical pre-marker audit transfer differs",
        )
        receipt = validated_audit(hist["result"])
        with active_context(
            claim, stack, receipt, "qualify", qualify_end, guard
        ) as ctx:
            prepared = scientific.qualify_first_e1(ctx, receipt)
            ctx.check("qualify")
        event(
            batch,
            "qualified",
            claim,
            pid=os.getpid(),
            historical_sha256=sha(canonical(receipt)),
            observed=time.monotonic(),
        )
        before(qualify_end)
        wait_file(batch / "activation_go.json", max_qualification + STAGES["arm"])
        arm = phase_record(batch, "arm", claim, guard)
        live = phase_record(batch, "live", claim, guard)
        go = checked_event(batch, "activation_go", claim, guard)
        require(
            go.get("worker_pid") == os.getpid()
            and go.get("marker_id")
            and live["started"] >= arm["started"]
            and live["started"] < arm["end"]
            and io().clear_census(go["host_before"]),
            "Private activation handoff differs",
        )
        read_marker(claim)
        before(arm["end"])
        with active_context(claim, stack, receipt, "live", live["end"], guard) as ctx:
            registered_session = owned_session_factory(ctx)
            outcome = scientific.run_first_e1(ctx, prepared, registered_session)
            code = result_code(outcome)
            ctx.check("live")
        returned = time.monotonic()
        event(
            batch,
            "live_return",
            claim,
            pid=os.getpid(),
            returned=returned,
            result=outcome,
        )
        before(live["end"])
    return code


def checked_ticket(guard, begun, script_pin, host_pin, owner_pid, owner_hash):
    consumed_history(guard)
    precondition("history.controls", previous_controls_absent, "exists")
    step("attempt.ticket")
    ticket = read(TICKET, guard)
    require(
        ticket.get("attempt") == ATTEMPT
        and ticket.get("role") == "owner-preflight"
        and ticket.get("host_sha256") == host_pin
        and ticket.get("script_sha256") == script_pin
        and ticket.get("owner_pid") == owner_pid
        and ticket.get("owner_sha256") == owner_hash
        and type(ticket.get("origin")) is str
        and float(ticket["origin"]) == begun,
        "Attempt3 preflight ticket does not match this owner",
    )
    return ticket


def ticket_for_claim(claim, guard):
    return checked_ticket(
        guard,
        claim["started_monotonic"],
        claim["script_sha256"],
        claim["host_sha256"],
        claim["owner_pid"],
        claim["owner_sha256"],
    )


def register(begun, script_pin, host_pin, owner_token, resources):
    step("runtime")
    shared().verify_venv_runtime()
    step("release")
    release(script_pin, host_pin)
    precondition("private.pipe", lambda: hexpin(owner_token), "invalid_ticket")
    precondition("marker.old", lambda: io().original_marker_absent(), "exists")
    precondition("marker.project", project_marker_absent, "exists")
    precondition(
        "legacy.claim",
        lambda: (
            not path(LEGACY_CLAIM).exists()
            and not path(LEGACY_CLAIM.with_suffix(".json.pending")).exists()
        ),
        "exists",
    )
    precondition(
        "legacy.reservation", lambda: not path(LEGACY_RESERVATION).exists(), "exists"
    )
    precondition(
        "attempt.claim",
        lambda: (
            not path(CLAIM).exists()
            and not path(CLAIM.with_suffix(".json.pending")).exists()
        ),
        "exists",
    )
    precondition(
        "attempt.reservation", lambda: not path(RESERVATION).exists(), "exists"
    )
    guard = io().HeldEvidence(resources.stack)
    step("attempt.ticket")
    checked_ticket(
        guard,
        begun,
        script_pin,
        host_pin,
        os.getppid(),
        sha(owner_token.encode("ascii")),
    )
    immutable = material(guard, script_pin, host_pin)
    precondition("power", io().host_ac_power, "ac_off_or_unknown")
    census = checked_census(begun + STAGES["preflight"])
    check_study_unused()
    step("clock")
    before(begun + STAGES["preflight"])
    precondition("marker.old", lambda: io().original_marker_absent(), "exists")
    precondition("marker.project", project_marker_absent, "exists")
    precondition(
        "legacy.claim",
        lambda: (
            not path(LEGACY_CLAIM).exists()
            and not path(LEGACY_CLAIM.with_suffix(".json.pending")).exists()
        ),
        "exists",
    )
    precondition(
        "legacy.reservation", lambda: not path(LEGACY_RESERVATION).exists(), "exists"
    )
    precondition("history.controls", previous_controls_absent, "exists")
    step("reservation.create")
    path(RESERVATION).mkdir()
    step("batch.create")
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%S%f")[:-3]
    batch = path(LOG_ROOT / ("x2_first_e1_attempt3_" + stamp))
    batch.mkdir()
    token = secrets.token_hex(32)
    kernel = shared().WindowsKernel()
    step("owner.identity")
    with kernel.process(os.getppid()) as owner_h:
        owner_pid, owner_birth, owner_image = kernel.identity(owner_h)
    require(
        owner_image in ("pwsh.exe", "powershell.exe"),
        "Personal owner PowerShell is required",
    )
    step("supervisor.identity")
    with kernel.process(os.getpid()) as self_h:
        supervisor_pid, supervisor_birth, supervisor_image = kernel.identity(self_h)
    require(
        supervisor_pid == os.getpid() and supervisor_image == "python.exe",
        "Private supervisor identity differs",
    )
    claim = {
        "owner_pid": owner_pid,
        "owner_birth": owner_birth,
        "owner_image": owner_image,
        "profile": PROFILE,
        "attempt": ATTEMPT,
        "registration_uuid": str(uuid.uuid4()),
        "log_dir": str(batch),
        "script_sha256": script_pin,
        "host_sha256": host_pin,
        "started_monotonic": begun,
        "c0_run_id": C0_RUN_ID,
        "first_e1_pin": ATTESTATION_PIN,
        "study": str(STUDY),
        "supervisor_pid": supervisor_pid,
        "supervisor_birth": supervisor_birth,
        "supervisor_image": supervisor_image,
        "handoff_sha256": sha(token.encode("ascii")),
        "owner_sha256": sha(owner_token.encode("ascii")),
        "inclusive_limit_s": TOTAL,
    }
    step("claim.publish")
    verified_claim(claim, script_pin, host_pin)
    for item in (CLAIM, batch / "registration.json", RESERVATION / "registration.json"):
        publish(item, claim)
        guard.hold(item)
    step("archive")
    archived = archive_sources(RESERVATION, guard)
    initial_manifest, before_m2 = io().file_custody(
        STUDY / "run_manifest.json", payload=True
    )
    require(
        same(initial_manifest, POST_ISSUE_MANIFEST_PIN),
        "Post-issuance C0 changed during archive",
    )
    write_bytes(RESERVATION / "before_m2_manifest.json", before_m2)
    initial_copy = guard.hold(
        RESERVATION / "before_m2_manifest.json", digest=initial_manifest["sha256"]
    )
    event(
        batch,
        "preparation",
        claim,
        immutable=immutable,
        archive=archived,
        initial_census=census,
        before_m2_manifest=initial_manifest,
        before_m2_copy=initial_copy,
    )
    resources.batch, resources.claim, resources.guard = batch, claim, guard
    step("registered")
    return batch, claim, token, immutable, guard


def archive_science(batch, result, guard):
    evidence = result.get("evidence_sha256")
    require(
        type(evidence) is dict and (evidence or not result["purpose_met"]),
        "Scientific outcome omitted its frozen evidence",
    )
    archive = path(batch / "scientific_evidence")
    archive.mkdir()
    records = {}
    for rel, pin in evidence.items():
        require(
            type(rel) is str and Path(rel).as_posix() == rel and hexpin(pin),
            "Malformed scientific receipt fingerprint",
        )
        src = path(ROOT / rel)
        require(
            STUDY in src.parents and src.suffix in (".json", ".jsonl"),
            "Scientific output outside the dedicated study",
        )
        identity = guard.hold(src, digest=pin)
        dest = archive / src.relative_to(STUDY)
        path(dest.parent).mkdir(parents=True, exist_ok=True)
        data = src.read_bytes()
        require(sha(data) == pin, "Scientific evidence changed during publication")
        write_bytes(dest, data)
        records[rel] = {"original": identity, "archive": guard.hold(dest, digest=pin)}
    return records


def verify_closed_science(scientific, context, outcome):
    code = result_code(outcome)
    checked = scientific.verify_first_e1(context, outcome)
    require(
        same(checked, outcome) and code == result_code(checked),
        "Worker and independently rebuilt E1/C0/ledger evidence disagree",
    )
    return code


def prove_no_pending_generation(batch, claim, generations):
    for i in range(1, 4):
        intent = batch / f"activation_intent_{i}.json"
        generation = batch / f"generation_{i}.json"
        if (
            path(intent.with_name(intent.name + ".pending")).exists()
            or path(generation.with_name(generation.name + ".pending")).exists()
        ):
            return False
        if path(intent).exists() != (i in generations.handles):
            return False
        if path(intent).exists():
            require(
                checked_event(batch, f"activation_intent_{i}", claim)["sequence"] == i,
                "Wrong native attempt handoff",
            )
    return True


def requires_scientific_start(result):
    """The C0 charge and ledger attempts apply equally to positive and negative scientific exits."""
    paid, row = result.get("paid_evaluations"), result.get("row")
    require(
        type(paid) is int and paid in (0, 1),
        "Missing original C0 paid evaluation count",
    )
    if paid:
        require(
            type(row) is dict
            and type(row.get("n_solves")) is int
            and 0 <= row["n_solves"] <= 3,
            "A paid native first-E1 receipt needs its one attributed row and attempted solve count",
        )
        return True
    require(
        row is None and result.get("purpose_met") is False,
        "Zero-spend disposition contradicts the ledger",
    )
    return False


def registered_generations(batch, claim, guard):
    identities = []
    for seq in range(1, 5):
        intent = batch / f"activation_intent_{seq}.json"
        generation = batch / f"generation_{seq}.json"
        require(
            not path(str(intent) + ".pending").exists()
            and not path(str(generation) + ".pending").exists(),
            "An Aspen registration is unfinished",
        )
        if not path(intent).exists() and not path(generation).exists():
            continue
        require(
            seq <= 3 and seq == len(identities) + 1, "Noncontiguous Aspen registrations"
        )
        issued = checked_event(batch, f"activation_intent_{seq}", claim, guard)
        record = checked_event(batch, f"generation_{seq}", claim, guard)
        identity = (record.get("pid"), record.get("started"))
        require(
            issued.get("sequence") == record.get("sequence") == seq
            and all(
                type(v) is int and v > 0
                for v in (
                    *identity,
                    record.get("owner_handle"),
                    record.get("supervisor_handle"),
                )
            )
            and identity not in identities,
            "Incomplete or conflicting Aspen registration",
        )
        identities.append(identity)
    return identities


def release_evidence(context):
    """Read starts, reached releases, and observed restart counters from the G1 journal."""
    require(context.phase in ("live", "closeout"), "No G1 journal before activation")
    check_context(context, context.phase)
    claim = dict(context.registration)
    identities = registered_generations(context.batch, claim, context.guard)
    # A live read must allow the registered journal writer to remain open. The
    # supervisor takes a denying, fingerprinted hold after the worker exits.
    guard = context.guard if context.phase == "closeout" else None
    evidence = session_evidence(context.batch, claim, guard, set(identities), False)
    require(
        evidence is not None,
        "Missing registered G1 journal cannot establish zero releases",
    )
    return {key: evidence[key] for key in ("starts", "attempts", "restart_counts")}


def session_evidence(batch, claim, guard, registered, paid_native):
    needs_native = paid_native or bool(registered)
    filename = batch / "session.jsonl"
    if not path(filename).exists():
        require(
            not needs_native and not registered,
            "No G1 journal for the paid native case",
        )
        return None
    fingerprint = guard.hold(filename) if guard is not None else None
    starts = []
    attempts = []
    restart_counts = []
    previous = claim["started_monotonic"]
    body = path(filename).read_bytes()
    require(not body or body.endswith(b"\n"), "Unfinished G1 journal record")
    lines = body.splitlines()
    for line in lines:
        row = strict(line)
        stamp, name, fields = row.get("monotonic"), row.get("event"), row.get("fields")
        require(
            row.get("claim_sha256") == claim_record(claim)
            and finite(stamp)
            and stamp >= previous
            and type(name) is str
            and type(fields) is dict,
            "G1 journal registration or chronology differs",
        )
        previous = stamp
        if name == "start":
            pair = (fields.get("pid"), fields.get("started"))
            require(
                pair in registered and pair not in starts,
                "G1 started a different generation",
            )
            starts.append(pair)
        elif name == "restart":
            # G1 increments before cleanup and emits this event in finally. A later
            # startup or reopen failure retains the counter. completed_solve resets it.
            count = fields.get("count")
            require(
                type(count) is int
                and len(restart_counts) < 2
                and (count == 1 or restart_counts == [1] and count == 2),
                "Invalid native first-E1 restart count",
            )
            restart_counts.append(count)
        elif name == "restart_limit":
            raise HostError("The G1 restart limit is outside this first-E1 release")
        elif name == "solve_release_attempt":
            require(
                set(fields) == {"sequence", "pid", "started"}
                and type(fields["sequence"]) is int
                and len(attempts) < 3
                and fields["sequence"] == len(attempts) + 1
                and starts
                and (fields["pid"], fields["started"]) == starts[-1],
                "G1 release invocation has no matching current generation or ordinal",
            )
            attempts.append(fields)
    require(
        not needs_native or (1 <= len(registered) <= 3 and set(starts) == registered),
        "An activated or paid evaluation needs a matching measured G1 start for each generation",
    )
    return {
        "file": fingerprint,
        "starts": [list(pair) for pair in starts],
        "attempts": attempts,
        "restart_counts": restart_counts,
        "records": len(lines),
    }


def verify_native_science(result, journal):
    paid = requires_scientific_start(result)
    require(
        journal is not None
        and same(
            result.get("host_release_evidence"),
            {k: journal[k] for k in ("starts", "attempts", "restart_counts")},
        )
        and len(journal["attempts"]) == (result["row"]["n_solves"] if paid else 0),
        "Scientific payment, release attempts or restart counters differ from the registered G1 journal",
    )


def stop_child(child, end):
    if child is None:
        return None
    before(end)
    if child.poll() is None:
        child.kill()  # Popen owns the exact native private process handle.
    code = child.wait(timeout=max(0, end - time.monotonic()))
    before(end)
    return code


def reap_private_children(
    auditor, worker, end, *, clock=time.monotonic, sleep=time.sleep
):
    """Observe both retained child handles fairly against one nonrenewable bound."""
    remaining = {
        role: child
        for role, child in (("worker", worker), ("auditor", auditor))
        if child is not None
    }
    ended = {}
    errors = []
    while remaining and clock() < end:
        for role, child in tuple(remaining.items()):
            if clock() >= end:
                break
            try:
                code = child.poll()  # Popen polls the existing handle without waiting.
            except Exception as failure:
                errors.append(failure)
                remaining.pop(role)
                continue
            if clock() >= end:
                break
            if code is not None:
                require(type(code) is int, "Invalid private process exit")
                ended[role] = code
                remaining.pop(role)
        left = end - clock()
        if remaining and left > 0:
            sleep(min(0.025, left))
    if errors:
        raise errors[0]
    if remaining:
        error = Deadline(end)
        error.add_note("Observed private exits: " + ", ".join(sorted(ended)))
        raise error
    return ended


def closed_release(resources, mode, outcome, actual_exit, final, cut, **extra):
    claim, batch = resources.claim, resources.batch
    require(io().clear_census(final), "Final host census is not clear")
    if resources.marker is not None:
        read_marker(claim)
    event(
        batch,
        "host_finish",
        claim,
        mode=mode,
        result=outcome,
        observed_worker_exit=actual_exit,
        cutoff=cut,
        finished_monotonic=time.monotonic(),
        observed_host_after=final,
        marker_identity=resources.marker_id,
        **extra,
    )
    before(cut)


def emergency(resources, clock, error):
    # Failure time is irrevocable, including a failure returning late. Interstage checks
    # never grant a new tail. All auxiliaries and each retained generation share it.
    now = time.monotonic()
    failed = min(now, clock.cutoff, getattr(error, "cutoff", clock.cutoff))
    owned_end, private_end, census_end, report_end = emergency_bounds(
        clock.origin, failed, now
    )
    if resources.claim is None:
        return REFUSED
    batch, claim = resources.batch, resources.claim
    try:
        worker_alive_at_failure = None
        if clock.current == "live" and resources.worker is not None:
            try:
                worker_alive_at_failure = resources.worker.poll() is None
                original = read_job_fault(
                    batch,
                    claim,
                    resources.worker.pid,
                    clock.started,
                    clock.cutoff,
                    worker_ended=not worker_alive_at_failure,
                    guard=resources.guard,
                    observation_limit=now,
                )
                if original is not None:
                    failed = min(failed, original.cutoff)
                elif (
                    witnessed_worker_return(
                        batch,
                        claim,
                        resources.worker.pid,
                        clock.started,
                        clock.cutoff,
                        guard=resources.guard,
                        observation_limit=now,
                    )
                    is None
                ):
                    failed = min(failed, clock.started)
            except Exception:
                failed = min(failed, clock.started)
            owned_end, private_end, census_end, report_end = emergency_bounds(
                clock.origin, failed, now
            )
        if path(batch / "owner_stop.json").exists():
            stop = checked_event(batch, "owner_stop", claim, resources.guard)
            require(
                finite(stop.get("cutoff")) and clock.origin <= stop["cutoff"] <= now,
                "Owner stop did not supply a valid original cutoff",
            )
            failed = min(failed, stop["cutoff"])
            owned_end, private_end, census_end, report_end = emergency_bounds(
                clock.origin, failed, now
            )
        event(
            batch,
            "emergency",
            claim,
            cutoff=failed,
            observed=now,
            reason=str(error),
            worker_running_at_failure=worker_alive_at_failure,
            end=report_end,
        )
        # Request termination of each *known* private child before waiting on
        # any one of them. Cleanup errors are retained without skipping peers.
        failures = []
        if resources.audit_job is not None:
            try:
                before(owned_end)
                if resources.audit_job.active():
                    before(owned_end)
                    resources.audit_job.kill()
            except Exception as cleanup_error:
                failures.append(cleanup_error)
        if resources.generations is not None:
            try:
                resources.generations.end_owned(owned_end)
            except Exception as cleanup_error:
                failures.append(cleanup_error)
        children = (resources.auditor, resources.worker)
        for child in children:
            if child is not None:
                try:
                    before(private_end)
                    if child.poll() is None:
                        child.kill()
                except Exception as cleanup_error:
                    failures.append(cleanup_error)
        code = None
        try:
            ended = reap_private_children(
                resources.auditor, resources.worker, private_end
            )
            code = ended.get("worker")
        except Exception as cleanup_error:
            failures.append(cleanup_error)
        if resources.audit_job is not None:
            try:
                check_job_empty(resources.audit_job, private_end)
            except Exception as cleanup_error:
                failures.append(cleanup_error)
        if failures:
            raise failures[0]
        require(type(code) is int, "Unobserved private worker exit")
        event(
            batch,
            "private_reaped",
            claim,
            worker_exit=code,
            observed=time.monotonic(),
            cutoff=private_end,
        )
        before(private_end)
        after = checked_census(census_end)
        before(report_end)
        gated = path(batch / "activation_go.json").exists()
        if resources.generations is not None:
            require(
                resources.generations.stopped()
                and prove_no_pending_generation(batch, claim, resources.generations),
                "Unresolved native activation or generation remains",
            )
        require(
            not path(batch / "activation_go.json.pending").exists(),
            "Interrupted native activation handoff",
        )
        require(
            not gated or (resources.generations is not None and code is not None),
            "Native activation state or worker shutdown is uncertain",
        )
        if resources.immutable is not None:
            recheck(resources.immutable)
        # A verified host interruption is still scientifically incomplete. Preserve
        # any paid work in its dedicated ledger. The owner must see both private
        # exits and the exact closed publication before reporting this negative result.
        result = {
            "exit_code": 27 if gated else REFUSED,
            "purpose_met": False,
            "disposition": "interrupted" if gated else "preflight_refused",
            "reason": str(error),
            "evidence_sha256": {},
        }
        identities = registered_generations(batch, claim, resources.guard)
        require(
            (not identities or gated)
            and len(identities)
            == (len(resources.generations.handles) if resources.generations else 0),
            "An ended generation lacks its registered activation or handle",
        )
        native_session = session_evidence(
            batch, claim, resources.guard, set(identities), False
        )
        closed_release(
            resources,
            "emergency",
            result,
            code,
            after,
            report_end,
            earliest_failure=failed,
            cutoffs=[owned_end, private_end, census_end, report_end],
            activated_handoff=gated,
            cause_stage=clock.current,
            generations=len(identities),
            native_session=native_session,
        )
        return result["exit_code"]
    except Exception as unverified:
        try:
            before(report_end)
            event(
                batch,
                "closeout_uncertain",
                claim,
                reason=str(error),
                closure_error=str(unverified),
                marker_retained=resources.marker is not None,
            )
        except Exception:
            pass
        return UNCERTAIN


def supervised(origin, script_pin, host_pin, owner_token):
    step("clock")
    clock = StageClock(origin)
    clock.begin("preflight", origin)
    with contextlib.ExitStack() as stack:
        res = SimpleNamespace(
            stack=stack,
            audit_job=None,
            auditor=None,
            worker=None,
            generations=None,
            marker=None,
            marker_id=None,
            claim=None,
            batch=None,
            phase="preflight",
            immutable=None,
        )
        try:
            batch, claim, token, inputs, guard = register(
                origin, script_pin, host_pin, owner_token, res
            )
            res.immutable = inputs
            event(
                batch,
                "phase_preflight",
                claim,
                phase="preflight",
                started=origin,
                transferred=clock.transferred,
                end=clock.cutoff,
            )
            wait_file(batch / "owner_admitted.json", clock.cutoff)
            admitted = checked_event(batch, "owner_admitted", claim, guard)
            require(
                admitted.get("owner_pid") == claim["owner_pid"]
                and admitted.get("supervisor_pid") == claim["supervisor_pid"]
                and not path(batch / "owner_stop.json").exists(),
                "Owner has not accepted this registration for its private worker",
            )
            before(clock.cutoff)
            stdout = stack.enter_context(path(batch / "worker_stdout.txt").open("xb"))
            stderr = stack.enter_context(path(batch / "worker_stderr.txt").open("xb"))
            child = res.worker = private_python(
                [str(HOST), "--private", script_pin, host_pin, str(origin)],
                stdin=subprocess.PIPE,
                stdout=stdout,
                stderr=stderr,
            )
            kernel = shared().WindowsKernel()
            worker_pid, worker_birth, worker_image = kernel.identity(int(child._handle))
            require(
                worker_pid == child.pid and worker_image == "python.exe",
                "Private worker identity differs",
            )
            remote_worker = duplicate_to_target(
                kernel, claim["owner_pid"], int(child._handle), owner=claim
            )
            event(
                batch,
                "owner_worker",
                claim,
                pid=worker_pid,
                started=worker_birth,
                image=worker_image,
                owner_handle=remote_worker,
            )
            child.stdin.write((token + "\n").encode("ascii"))
            child.stdin.close()
            wait_file(batch / "worker_ready.json", clock.cutoff, child)
            readiness = checked_event(batch, "worker_ready", claim, guard)
            require(
                readiness.get("pid") == child.pid
                and readiness.get("parent") == os.getpid(),
                "Wrong private worker",
            )
            res.generations = SupervisorGenerations(
                shared().WindowsKernel(), batch, claim, guard, stack
            )
            res.phase = "historical"
            end = phase_event(clock, "historical", batch, claim)
            historical_event = historical(batch, claim, res, end)
            res.phase = "qualify"
            end = phase_event(clock, "qualify", batch, claim)
            wait_file(batch / "qualified.json", end, child)
            verified = checked_event(batch, "qualified", claim, guard)
            require(
                verified.get("pid") == child.pid
                and verified.get("historical_sha256")
                == sha(canonical(historical_event["result"])),
                "Private worker qualification does not match the signed audit",
            )
            res.phase = "arm"
            arm_end = phase_event(clock, "arm", batch, claim)
            marker_id = make_marker(claim, res)

            def release_worker(fresh):
                require(
                    legacy_absent() and project_marker_absent(),
                    "Separate attempt or project-side marker before worker release",
                )
                res.phase = "live"
                phase_event(clock, "live", batch, claim)
                before(arm_end)
                require(
                    not path(batch / "owner_stop.json").exists(),
                    "Owner ended the arming clock",
                )
                event(
                    batch,
                    "activation_go",
                    claim,
                    worker_pid=child.pid,
                    host_before=fresh,
                    marker_id=marker_id,
                    observed=time.monotonic(),
                )

            armed_release(
                claim,
                res,
                io().host_ac_power,
                checked_census,
                lambda: recheck(inputs),
                check_study_unused,
                release_worker,
                arm_end,
            )
            while True:
                record = observed_worker_transition(
                    batch, claim, child, clock.started, clock.cutoff, guard
                )
                if record is not None:
                    break
                before(clock.cutoff)
                res.generations.collect()
                time.sleep(min(0.025, max(0, clock.cutoff - time.monotonic())))
            before(clock.cutoff)
            res.phase = "closeout"
            close_end = phase_event(clock, "closeout", batch, claim, record["returned"])
            actual = child.wait(timeout=max(0, close_end - time.monotonic()))
            before(close_end)
            require(
                actual == result_code(record["result"]),
                "Actual worker exit and science result disagree",
            )
            require(
                res.generations.stopped()
                and prove_no_pending_generation(batch, claim, res.generations),
                "An Aspen generation remains uncertain",
            )
            install_sources()
            independent = science()
            with active_context(
                claim, stack, historical_event["result"], "closeout", close_end, guard
            ) as ctx:
                code = verify_closed_science(independent, ctx, record["result"])
                ctx.check("closeout")
            identities = {value[:2] for value in res.generations.handles.values()}
            native_session = session_evidence(
                batch,
                claim,
                guard,
                identities,
                requires_scientific_start(record["result"]),
            )
            verify_native_science(record["result"], native_session)
            archived = archive_science(batch, record["result"], guard)
            recheck(inputs)
            after = checked_census(close_end)
            closed_release(
                res,
                "ordinary",
                record["result"],
                actual,
                after,
                close_end,
                scientific_archive=archived,
                worker_return=record["returned"],
                generations=len(res.generations.handles),
                native_session=native_session,
            )
            return code
        except Exception as error:
            if trace is not None:
                try:
                    trace.failed(error)
                except Exception:
                    pass
            return emergency(res, clock, error)
        finally:
            if res.audit_job is not None:
                res.audit_job.close()


# The first two readings in the paste precede all filesystem and process work.
# The owner observes the actual closed publication after both private exits. Only
# then may the matching marker be removed through its validated kernel handle.
OWNER_POWERSHELL = r"""
param([long]$firstTicks,[datetime]$firstUtc,[string]$hostPin,[string]$scriptPin)
$ErrorActionPreference='Stop'
$frequency=[long][Diagnostics.Stopwatch]::Frequency
$clock={ [Diagnostics.Stopwatch]::GetTimestamp()/[double]$frequency }
$origin=$firstTicks/[double]$frequency
$root='C:\work\Sketch2Simulation_FYR_fork'
$nativeRoot='C:\work\S2S_codex_work\runs'
$legacyReg=Join-Path $nativeRoot 'x2_first_e1_attempt.json'
$legacyReservation=Join-Path $root 'runs\first_e1_host_run6'
$previousReg=Join-Path $nativeRoot 'x2_first_e1_attempt2_claim.json'
$previousReservation=Join-Path $root 'runs\first_e1_host_run6_attempt2'
$previousTicket=Join-Path $nativeRoot 'x2_first_e1_attempt2_preflight.json'
$previousDiagnosis=Join-Path $nativeRoot 'x2_first_e1_attempt2_diagnosis.json'
$reg=Join-Path $nativeRoot 'x2_first_e1_attempt3_claim.json'
$reservation=Join-Path $root 'runs\first_e1_host_run6_attempt3'
$ticketPath=Join-Path $nativeRoot 'x2_first_e1_attempt3_preflight.json'
$diagnosisPath=Join-Path $nativeRoot 'x2_first_e1_attempt3_diagnosis.json' 
$marker='C:\Users\haoch\AppData\Local\Claude-Data\claude_pzs8sxrjxfjjc\side-session-notes\local_32b3db0d-3163-4422-8584-e6563abb5390\HYSYS_RUN_IN_PROGRESS.md'
$projectMarker=Join-Path $root 'logs\codex_notes\HYSYS_RUN_IN_PROGRESS.md'
$base='C:\Users\haoch\AppData\Local\Python\pythoncore-3.13-64\python.exe'
$python=Join-Path $root '.venv\Scripts\python.exe'
$hostPath=Join-Path $root 'tools\hysys_probes\hysys_owner_first_e1_attempt3.py'
$scriptPath=Join-Path $root 'tools\hysys_probes\hysys_cs4_first_e1_base.py'
$utf8=[Text.UTF8Encoding]::new($false)
$sha=[Security.Cryptography.SHA256]::Create()
$hex={param($bytes) [BitConverter]::ToString($bytes).Replace('-','').ToLowerInvariant()}
$absenceGuards=[ordered]@{
    'prior.claim'=$legacyReg; 'prior.claim.pending'=($legacyReg+'.pending'); 'prior.reservation'=$legacyReservation
    'replacement.claim'=$reg; 'replacement.claim.pending'=($reg+'.pending'); 'replacement.reservation'=$reservation
    'replacement.ticket'=$ticketPath; 'replacement.diagnosis'=$diagnosisPath
    'replacement.ticket.pending'=($ticketPath+'.pending'); 'replacement.diagnosis.pending'=($diagnosisPath+'.pending')
    'replacement.ticket.pending_family'=$ticketPath; 'replacement.diagnosis.pending_family'=$diagnosisPath
    'consumed.claim'=$previousReg; 'consumed.claim.pending'=($previousReg+'.pending'); 'consumed.reservation'=$previousReservation
    'consumed.ticket.pending'=($previousTicket+'.pending'); 'consumed.diagnosis.pending'=($previousDiagnosis+'.pending')
    'consumed.ticket.pending_family'=$previousTicket; 'consumed.diagnosis.pending_family'=$previousDiagnosis
    'prior.batch.batch_family'=(Join-Path $nativeRoot 'x2_first_e1_'); 'consumed.batch.batch_family'=(Join-Path $nativeRoot 'x2_first_e1_attempt2_')
    'marker.original'=$marker; 'marker.project'=$projectMarker
}
$runtimeGuards=[ordered]@{
    'consumed.ticket'=@{path=$previousTicket;sha256='180f5e58ada8d037fc2edc577f633d9f1ffc35e5d172bf2b4ad2a248b88400b4'}
    'consumed.diagnosis'=@{path=$previousDiagnosis;sha256='3cb3e0b88ed240aa54e3201bd7ccc0f55e8777e431d487a9a02aee81433e450e'}
    'runtime.owner'=@{path=$hostPath;sha256=$hostPin}
    'runtime.science'=@{path=$scriptPath;sha256=$scriptPin}
    'runtime.base_interpreter'=@{path=$base;sha256='7c2fc2b303a4ee3cc14cc17b47bc6e8bca98c78792edd123b846a560da44b203'}
    'runtime.venv_interpreter'=@{path=$python;sha256='4e67d9e9a3673aa7b6219f1280d5ec3f1b6c0d5bd98ea8688c72d0cb7582d664'}
    'runtime.venv_configuration'=@{path=(Join-Path $root '.venv\pyvenv.cfg');sha256='0ee173c892eaee50a6d9110a5ac73ff89dec299a12aafbb048b1f1795a7295b9'}
}
$held=[Collections.Generic.List[IDisposable]]::new()
$proc=$null
$claim=$null
$batch=$null
$regHash=$null
$firstFailure=$null
$reader=$null
$ticketMade=$false
$ownerStage='initialization'
$ownerCause='unobserved'
$end=$origin+155
$mainEnd=$origin+8559
$inclusiveEnd=$origin+8809
$stage=0
$phases=@('preflight','historical','qualify','arm','live','closeout')
$budgets=@(155,120,120,155,7654,155)
function Enable-DiagnosticPipe([Diagnostics.ProcessStartInfo]$info) {
    $info.UseShellExecute=$false
    $info.RedirectStandardError=$true
}
function Connect-DiagnosticPipe($reader,[Diagnostics.Process]$child) {
    $reader.Start($child.StandardError.BaseStream)
}
function Get-AttemptRegistrationState([bool]$validated,[bool]$claimSeen,[bool]$reservationSeen,[bool]$batchCopySeen,[bool]$admissionSeen) {
    if ($validated -and $claimSeen -and $reservationSeen -and $batchCopySeen) {
        if($admissionSeen) {return 'owner_admission_observed'}
        return 'registration_observed'
    }
    if (-not ($validated -or $claimSeen -or $reservationSeen -or $batchCopySeen -or $admissionSeen)) {return 'no_registration_observed'}
    return 'partial_or_unverified'
}
function Read-WitnessedRecord([string]$file) {
    Test-Plain $file
    $stream=[IO.File]::OpenRead($file)
    $algorithm=[Security.Cryptography.SHA256]::Create()
    try {
        if($stream.Length -le 0 -or $stream.Length -gt 65536) {throw 'Invalid control size.'}
        $digest=[BitConverter]::ToString($algorithm.ComputeHash($stream)).Replace('-','').ToLowerInvariant()
        $stream.Position=0
        $decoder=[IO.StreamReader]::new($stream,[Text.UTF8Encoding]::new($false,$true),$false,1024,$true)
        try {$data=$decoder.ReadToEnd() | ConvertFrom-Json -ErrorAction Stop} finally {$decoder.Dispose()}
        return @{hash=$digest;data=$data}
    } finally {$algorithm.Dispose();$stream.Dispose()}
}
function Get-WitnessedRegistration {
    try {
        $validated=$null -ne $claim -and $null -ne $batch
        $claimSeen=Test-Marker $reg
        $reservationDir=Test-Marker $reservation
        $reserved=$false
        if ($reservationDir) {$reserved=Test-Marker (Join-Path $reservation 'registration.json')}
        $batchSeen=$false
        $admissionSeen=$false
        if ($null -ne $batch) {
            $batchSeen=Test-Marker (Join-Path $batch 'registration.json')
            $admissionSeen=Test-Marker (Join-Path $batch 'owner_admitted.json')
        }
        if ((Test-Marker ($reg+'.pending')) -or ($reservationDir -and -not $reserved)) {return 'partial_or_unverified'}
        $state=Get-AttemptRegistrationState $validated $claimSeen $reserved $batchSeen $admissionSeen
        if ($state -notin @('registration_observed','owner_admission_observed')) {return $state}
        if ($regHash -cnotmatch '^[0-9a-f]{64}$') {return 'partial_or_unverified'}
        foreach($file in @($reg, (Join-Path $batch 'registration.json'), (Join-Path $reservation 'registration.json'))) {
            if ((Read-WitnessedRecord $file).hash -cne $regHash) {return 'mismatched_evidence'}
        }
        if ($admissionSeen) {
            $admission=(Read-WitnessedRecord (Join-Path $batch 'owner_admitted.json')).data
            if (@($admission.PSObject.Properties).Count -ne 4 -or
                $admission.registration_uuid -isnot [string] -or $admission.claim_sha256 -isnot [string] -or
                $admission.registration_uuid -cne $claim.registration_uuid -or $admission.claim_sha256 -cne $regHash -or
                ($admission.owner_pid -isnot [int] -and $admission.owner_pid -isnot [long]) -or
                ($admission.supervisor_pid -isnot [int] -and $admission.supervisor_pid -isnot [long]) -or
                $admission.owner_pid -ne $claim.owner_pid -or $admission.supervisor_pid -ne $claim.supervisor_pid) {return 'mismatched_evidence'}
        }
        return $state
    } catch {return 'unreadable_evidence'}
}
function Seal-DiagnosticPipe($reader) {
    if ($null -ne $reader) {$reader.Seal()}
}
function Get-DiagnosticSummary($reader,[int]$actualExit) {
    $check=if ($null -ne $reader) {$reader.LastCheck} else {'unobserved'}
    $failure=if ($null -ne $reader) {$reader.Failure} else {'none'}
    $status=if ($null -eq $reader -or -not $reader.Started) {'unavailable'} elseif ($reader.Issue -ne 'none') {$reader.Issue} elseif ($reader.Ended) {'closed'} elseif($reader.Sealed) {'sealed_open'} else {'open'}
    $observed=if($actualExit -ge 0){$actualExit}else{$null}
    $active=if($null -ne $reader -and $reader.LastActive -ge 0){$reader.LastActive}else{$null}
    return [ordered]@{check=$check;failure=$failure;stream_status=$status;exit_code=$observed;last_active=$active}
}
function Format-DiagnosticReport($summary,[string]$ownerStage,[string]$registrationState,[string]$label) {
    $exitText=if ($null -eq $summary.exit_code) {'unobserved'} else {[string]$summary.exit_code}
    $countText=if($null -ne $summary.last_active){'; last timely job active count '+$summary.last_active}else{''}
    return 'Attempt3 preflight: owner '+$ownerStage+'; supervisor check '+$label+'; cause '+$summary.failure+$countText+'; stream '+$summary.stream_status+'; actual exit '+$exitText+'; registration '+$registrationState+'.'
}
function Assert-Time([double]$bound) {if ((& $clock) -ge $bound) {throw 'The observed owner deadline expired.'}}
function Test-Marker([string]$file) {
    try {$null=[IO.File]::GetAttributes($file);return $true}
    catch [IO.FileNotFoundException] {return $false}
    catch [IO.DirectoryNotFoundException] {return $false}
}
function Test-Plain([string]$value) {
    $p=[IO.Path]::GetFullPath($value)
    if ($p -cne $value) {throw 'Noncanonical registered path.'}
    while ($p) {
        if (([IO.File]::Exists($p) -or [IO.Directory]::Exists($p)) -and
            (([IO.File]::GetAttributes($p) -band [IO.FileAttributes]::ReparsePoint) -ne 0)) {throw 'Reparse in registered path.'}
        $parent=[IO.Directory]::GetParent($p)
        if ($null -eq $parent) {break}
        $p=$parent.FullName
    }
}
function Get-OwnerFailureKind([Exception]$errorValue) {
    $item=$errorValue
    for($i=0;$null -ne $item -and $i -lt 6;$i++) {
        if ($item -is [IO.FileNotFoundException] -or $item -is [IO.DirectoryNotFoundException]) {return 'missing'}
        if ($item -is [UnauthorizedAccessException]) {return 'denied'}
        if ($item -is [IO.IOException] -and ($item.HResult -band 65535) -in @(32,33)) {return 'sharing'}
        $item=$item.InnerException
    }
    return 'unavailable'
}
function Test-OwnerPendingFamily([string]$fixedFile,[bool]$batchFamily=$false) {
    $directory=[IO.Path]::GetDirectoryName($fixedFile)
    $name=[IO.Path]::GetFileName($fixedFile)
    $pattern='^'+[regex]::Escape($name)+'\.[0-9a-fA-F]{32}\.pending$'
    $filter=$name+'.*.pending'
    if ($batchFamily) {$filter=$name+'????????T?????????';$pattern='^'+[regex]::Escape($name)+'[0-9]{8}T[0-9]{9}$'}
    foreach ($pending in [IO.Directory]::EnumerateFileSystemEntries($directory,$filter)) {
        Assert-Time $end
        if ([regex]::IsMatch([IO.Path]::GetFileName($pending),$pattern,([Text.RegularExpressions.RegexOptions]::IgnoreCase -bor [Text.RegularExpressions.RegexOptions]::CultureInvariant))) {return $true}
    }
    return $false
}
function Confirm-OwnerPreflight($guards,$runtimeGuards,[ref]$stageName,[ref]$causeName) {
    foreach($guard in $guards.GetEnumerator()) {
        $stageName.Value=[string]$guard.Key
        $causeName.Value='deadline'
        Assert-Time $end
        $causeName.Value='unavailable'
        try {
            $exists=if ($guard.Key.EndsWith('.pending_family',[StringComparison]::Ordinal)) {
                Test-OwnerPendingFamily $guard.Value
            } elseif ($guard.Key.EndsWith('.batch_family',[StringComparison]::Ordinal)) {
                Test-OwnerPendingFamily $guard.Value $true
            } else {Test-Marker $guard.Value}
        } catch {
            $causeName.Value=if ((& $clock) -ge $end) {'deadline'} else {Get-OwnerFailureKind $_.Exception}
            throw
        }
        if ($exists) {$causeName.Value='present';throw 'A prior control or marker exists.'}
    }
    foreach($runtimeGuard in $runtimeGuards.GetEnumerator()) {
        $stageName.Value=[string]$runtimeGuard.Key
        $causeName.Value='deadline'
        Assert-Time $end
        $file=$runtimeGuard.Value.path
        $causeName.Value='unavailable'
        try {
            Test-Plain $file
            $f=[IO.File]::OpenRead($file)
            $held.Add($f)
            $digest=& $hex $sha.ComputeHash($f)
        } catch {$causeName.Value=Get-OwnerFailureKind $_.Exception;throw}
        if ($digest -cne $runtimeGuard.Value.sha256) {$causeName.Value='digest_mismatch';throw 'Reviewed runtime or source differs.'}
    }
    $causeName.Value='unobserved'
}
function Test-JobFaultWire([string]$raw) {
    # Python emits one flat, sorted, compact ASCII JSON record and exactly one LF.
    # Validate before either PowerShell's JSON parser can silently collapse keys.
    $number='-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?'
    $nullable='(?:null|0|[1-9][0-9]{0,9})'
    $uuid='[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}'
    $pattern='\A\{"claim_sha256":"[0-9a-f]{64}","cutoff":'+$number+',"kind":"(?:census_deadline|job_closure_deadline|job_query_error)","last_active":'+$nullable+',"native_code":'+$nullable+',"observed":'+$number+',"registration_uuid":"'+$uuid+'","worker_pid":[1-9][0-9]{0,9}\}\n\z'
    return ($raw.Length -le 2048 -and [regex]::IsMatch($raw,$pattern,[Text.RegularExpressions.RegexOptions]::CultureInvariant))
}
function Read-Proof([string]$file,[long]$maxBytes=0,[bool]$registeredEvent=$false) {
    Test-Plain $file
    $f=[IO.File]::OpenRead($file)
    $held.Add($f)
    if ($maxBytes -gt 0 -and ($f.Length -le 0 -or $f.Length -gt $maxBytes)) {throw 'Bounded control has invalid size.'}
    $id=[FirstE1Attempt3Kernel]::Id($f.SafeFileHandle)
    $digest=& $hex $sha.ComputeHash($f)
    $f.Position=0
    if ($registeredEvent -or $maxBytes -gt 0) {
        $reader=[IO.StreamReader]::new($f,[Text.UTF8Encoding]::new($false,$true),$false,1024,$true)
        try {$raw=$reader.ReadToEnd()} finally {$reader.Dispose()}
        if ($maxBytes -gt 0 -and -not (Test-JobFaultWire $raw)) {throw 'Malformed canonical private job-fault bytes.'}
        if ($registeredEvent -and -not [FirstE1Attempt3JsonProof]::IsObjectDocument($raw)) {throw 'Ambiguous or malformed registered event.'}
        $data=$raw | ConvertFrom-Json -ErrorAction Stop
    } else {
        $data=[IO.StreamReader]::new($f,$utf8,$true,1024,$true).ReadToEnd() | ConvertFrom-Json -ErrorAction Stop
    }
    $eventRaw=if ($registeredEvent) {$raw} else {$null}
    return @{data=$data;hash=$digest;identity=$id;raw=$eventRaw}
}
function Write-ReceiptBytes([IO.FileStream]$stream,[byte[]]$data) {
    $stream.Write($data,0,$data.Length)
    $stream.Flush($true)
}
function Write-New([string]$file,[byte[]]$data) {
    Test-Plain $file
    $f=[IO.FileStream]::new($file,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None,4096,[IO.FileOptions]::WriteThrough)
    try {Write-ReceiptBytes $f $data} finally {$f.Dispose()}
}
function Publish-Control([string]$file,[byte[]]$data,[double]$cut) {
    Test-Plain $file
    $pending=$file+'.'+[guid]::NewGuid().ToString('N')+'.pending'
    Test-Plain $pending
    $created=$false
    $moved=$false
    try {
        Assert-Time $cut
        $f=[IO.FileStream]::new($pending,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None,4096,[IO.FileOptions]::WriteThrough)
        $created=$true
        try {Write-ReceiptBytes $f $data} finally {$f.Dispose()}
        Assert-Time $cut
        # File.Move(source,destination) refuses to replace an existing record on both runtimes.
        [IO.File]::Move($pending,$file)
        $moved=$true
        Assert-Time $cut
    } finally {
        if ($created -and -not $moved) {
            try {[IO.File]::Delete($pending)}
            catch {Write-Warning ('Preserve the unpublished control file for inspection: '+$pending)}
        }
    }
}
function Event-Record([string]$name) {
    $limit=if ($name -ceq 'job_fault') {2048} else {0}
    $entry=Read-Proof (Join-Path $batch ($name+'.json')) $limit $true
    $names=@($entry.data.PSObject.Properties | ForEach-Object {$_.Name})
    if ($entry.data -isnot [pscustomobject] -or [array]::IndexOf($names,'claim_sha256') -lt 0 -or [array]::IndexOf($names,'registration_uuid') -lt 0 -or
        $entry.data.claim_sha256 -isnot [string] -or $entry.data.registration_uuid -isnot [string] -or
        -not [string]::Equals($entry.data.claim_sha256,$regHash,[StringComparison]::Ordinal) -or
        -not [string]::Equals($entry.data.registration_uuid,$claim.registration_uuid,[StringComparison]::Ordinal)) {throw 'Foreign host receipt.'}
    return $entry
}
function Is-Numeric($v) {
    return (($v -is [int] -or $v -is [long] -or $v -is [double] -or $v -is [decimal]) -and
        -not [double]::IsNaN([double]$v) -and -not [double]::IsInfinity([double]$v))
}
function Test-PrivateWorkerReturn($entry,$worker,$live,$activation,$observationLimit) {
    if ($entry -isnot [pscustomobject] -or $entry.result -isnot [pscustomobject] -or $activation -isnot [pscustomobject]) {return $false}
    $goNames=@($activation.PSObject.Properties | ForEach-Object {$_.Name})
    if ([array]::IndexOf($goNames,'worker_pid') -lt 0 -or [array]::IndexOf($goNames,'observed') -lt 0 -or
        ($activation.worker_pid -isnot [int] -and $activation.worker_pid -isnot [long]) -or $activation.worker_pid -ne $worker.pid -or
        -not (Is-Numeric $activation.observed) -or $activation.observed -lt $live.started -or -not (Is-Numeric $observationLimit)) {return $false}
    $names=@($entry.PSObject.Properties | ForEach-Object {$_.Name})
    foreach($name in @('pid','returned','result')) {if([array]::IndexOf($names,$name) -lt 0){return $false}}
    $r=$entry.result
    $fields=@($r.PSObject.Properties | ForEach-Object {$_.Name})
    foreach($name in @('exit_code','purpose_met','disposition')) {if([array]::IndexOf($fields,$name) -lt 0){return $false}}
    return (($entry.pid -is [int] -or $entry.pid -is [long]) -and $entry.pid -eq $worker.pid -and
        (Is-Numeric $entry.returned) -and $entry.returned -ge $activation.observed -and $entry.returned -lt $live.end -and $entry.returned -le $observationLimit -and
        ($r.exit_code -is [int] -or $r.exit_code -is [long]) -and $r.exit_code -ge 0 -and $r.exit_code -lt 125 -and
        $r.exit_code -notin @(27,28,29) -and $r.purpose_met -is [bool] -and $r.purpose_met -eq ($r.exit_code -eq 0) -and
        $r.disposition -is [string] -and $r.disposition.Length -gt 0)
}
function Confirm-PublicationTimes([double]$origin,[double]$finished,[double]$exitElapsed,[double]$sampleElapsed,
                                 [double]$issued,[double]$observedElapsed,[double]$bound,
                                 [long]$firstTicksUtc,[long]$exitTicksUtc,[long]$sampleTicksUtc,[long]$birthTicksUtc) {
    if($finished -lt $origin -or ($finished-$origin) -gt $exitElapsed -or $exitElapsed -gt $sampleElapsed -or
       $sampleElapsed -gt $issued -or $issued -gt $observedElapsed -or $firstTicksUtc -le 0 -or
       $firstTicksUtc -gt $exitTicksUtc -or $exitTicksUtc -gt $sampleTicksUtc -or
       [Math]::Abs(($exitTicksUtc-$firstTicksUtc)/1e7-$exitElapsed) -ge 1 -or
       [Math]::Abs(($sampleTicksUtc-$firstTicksUtc)/1e7-$sampleElapsed) -ge 1) {throw 'Inconsistent owner clock anchors.'}
    $mapped=@((($birthTicksUtc-$firstTicksUtc)/1e7), ($exitElapsed+($birthTicksUtc-$exitTicksUtc)/1e7), ($sampleElapsed+($birthTicksUtc-$sampleTicksUtc)/1e7))
    $minimum=[Math]::Min($mapped[0],[Math]::Min($mapped[1],$mapped[2]))
    $maximum=[Math]::Max($mapped[0],[Math]::Max($mapped[1],$mapped[2]))
    if($maximum-$minimum -ge 1 -or $maximum+1 -ge $bound-$origin) {throw 'Ambiguous or late NTFS publication time.'}
    foreach($when in $mapped){if([Math]::Abs($when-$observedElapsed) -ge 1){throw 'Publication birth differs from the actual observation.'}}
}
function Get-FinalEvent([string]$name) {
    $file=Join-Path $batch ($name+'.json')
    if (Test-Marker ($file+'.pending')) {throw ('Unfinished host handoff: '+$name)}
    if (Test-Marker $file) {return Event-Record $name}
    return $null
}
function Assert-FinalFields($value,[string[]]$expected) {
    if ($value -isnot [pscustomobject]) {throw 'Invalid terminal record object.'}
    $names=@($value.PSObject.Properties | ForEach-Object {$_.Name})
    foreach($key in $expected) {if([array]::IndexOf($names,$key) -lt 0){throw ('Missing terminal field: '+$key)}}
}
function Test-FinalClearCensus($value) {
    Assert-FinalFields $value @('may_start','running','unreadable')
    return ($value.may_start -is [bool] -and $value.may_start -and $value.running -is [array] -and
        $value.running.Length -eq 0 -and $value.unreadable -is [array] -and $value.unreadable.Length -eq 0 -and $null -eq $value.error)
}
function Confirm-FinalWorkerReturn($finishProof,$worker,$alarm,[bool]$jobFaultSeen,[string]$lastPhase) {
    $data=$finishProof.data
    Assert-FinalFields $data @('mode','result','cutoff','finished_monotonic','observed_worker_exit','marker_identity')
    $finished=$data.finished_monotonic
    if (-not (Is-Numeric $finished) -or -not (Is-Numeric $data.cutoff) -or $finished -lt $origin -or $finished -ge $data.cutoff -or
        ($data.observed_worker_exit -isnot [int] -and $data.observed_worker_exit -isnot [long])) {throw 'Invalid frozen host finish or private exit.'}
    $ordinary=[string]::Equals($data.mode,'ordinary',[StringComparison]::Ordinal)
    if (-not $ordinary -and -not [string]::Equals($data.mode,'emergency',[StringComparison]::Ordinal)) {throw 'Unknown host-finish mode.'}
    $liveFailure=-not $ordinary -and [string]::Equals($lastPhase,'live',[StringComparison]::Ordinal)
    $closing=[string]::Equals($lastPhase,'closeout',[StringComparison]::Ordinal)
    $faultProof=Get-FinalEvent 'job_fault'
    $stopProof=Get-FinalEvent 'owner_stop'
    $reapedProof=Get-FinalEvent 'private_reaped'
    $alarmProof=Get-FinalEvent 'emergency'
    $terminal=Get-FinalEvent 'live_return'
    $activation=Get-FinalEvent 'activation_go'
    $live=Get-FinalEvent 'phase_live'
    $close=Get-FinalEvent 'phase_closeout'
    if ($jobFaultSeen -and $null -eq $faultProof) {throw 'Previously witnessed private fault is missing.'}
    if ($closing -ne ($null -ne $close)) {throw 'Closing phase and host record differ.'}
    if (($null -ne $terminal -or $null -ne $activation -or $null -ne $faultProof -or $liveFailure -or $closing) -and $null -eq $live) {throw 'Missing registered live phase.'}
    if ($null -ne $live) {
        Assert-FinalFields $live.data @('started','end')
        if (-not (Is-Numeric $live.data.started) -or -not (Is-Numeric $live.data.end)) {throw 'Invalid live phase at host close.'}
    }
    if ($null -ne $activation) {
        $arm=Get-FinalEvent 'phase_arm'
        if($null -eq $arm){throw 'Missing arming record for a worker activation.'}
        Assert-FinalFields $arm.data @('end')
        Assert-FinalFields $activation.data @('worker_pid','observed','marker_id','host_before')
        $go=$activation.data
        if (($go.worker_pid -isnot [int] -and $go.worker_pid -isnot [long]) -or $go.worker_pid -ne $worker.pid -or
            -not (Is-Numeric $go.observed) -or -not (Is-Numeric $arm.data.end) -or $go.observed -lt $live.data.started -or
            $go.observed -ge $arm.data.end -or $go.marker_id -isnot [string] -or $go.marker_id -cnotmatch '^[0-9a-f]{16}:[0-9a-f]{32}\z' -or
            -not [string]::Equals($go.marker_id,$data.marker_identity,[StringComparison]::Ordinal) -or
            -not (Test-FinalClearCensus $go.host_before)) {throw 'Unverified release, worker, marker or activation time.'}
    }
    $limit=$finished
    if ($ordinary) {
        if(-not $closing -or $null -eq $terminal -or $null -ne $alarmProof -or $null -ne $reapedProof -or $null -ne $stopProof -or $null -ne $faultProof) {throw 'Ordinary closure lacks its exact handoffs.'}
        Assert-FinalFields $data @('worker_return')
    } else {
        Assert-FinalFields $data @('cause_stage','earliest_failure','cutoffs','activated_handoff')
        if ($null -eq $alarmProof -or $null -eq $reapedProof -or $null -eq $alarm -or -not [string]::Equals($data.cause_stage,$lastPhase,[StringComparison]::Ordinal)) {throw 'Emergency records or final reached phase differ.'}
        $alarm=$alarmProof.data
        $reaped=$reapedProof.data
        Assert-FinalFields $alarm @('cutoff','observed')
        Assert-FinalFields $reaped @('observed','cutoff','worker_exit')
        Assert-FinalFields $data.result @('exit_code','purpose_met','disposition')
        $cause=Get-FinalEvent ('phase_'+$lastPhase)
        if ($null -eq $cause -or -not (Is-Numeric $cause.data.end) -or
            -not (Is-Numeric $alarm.cutoff) -or -not (Is-Numeric $alarm.observed) -or -not (Is-Numeric $data.earliest_failure) -or
            $alarm.cutoff -lt $origin -or $alarm.cutoff -gt $alarm.observed -or $alarm.cutoff -gt $cause.data.end -or $data.earliest_failure -ne $alarm.cutoff -or
            -not (Is-Numeric $reaped.observed) -or -not (Is-Numeric $reaped.cutoff) -or
            $reaped.observed -lt $alarm.observed -or $reaped.observed -gt $finished -or $reaped.observed -ge $reaped.cutoff -or
            ($reaped.worker_exit -isnot [int] -and $reaped.worker_exit -isnot [long]) -or $reaped.worker_exit -ne $data.observed_worker_exit) {throw 'Emergency alarm, retained worker or frozen reaping time differs.'}
        $base=[Math]::Min([double]$alarm.cutoff,($origin+8559))
        $cutoffs=@(($base+110),($base+120),($base+240),[Math]::Min(($base+250),($origin+8809)))
        if($data.cutoffs -isnot [array] -or $data.cutoffs.Count -ne 4) {throw 'Invalid emergency bounds.'}
        for($i=0;$i -lt 4;$i++){if(-not (Is-Numeric $data.cutoffs[$i]) -or $data.cutoffs[$i] -ne $cutoffs[$i]) {throw 'Emergency cutoff changed.'}}
        if($reaped.cutoff -ne $cutoffs[1] -or $data.cutoff -ne $cutoffs[3]) {throw 'Private or final cutoff changed.'}
        if($null -ne $stopProof -and (-not (Is-Numeric $stopProof.data.cutoff) -or $alarm.cutoff -gt $stopProof.data.cutoff)) {throw 'Owner issued an earlier stop.'}
        $gated=$null -ne $activation
        $outcome=if($gated){27}else{28}
        $disposition=if($gated){'interrupted'}else{'preflight_refused'}
        if($data.activated_handoff -isnot [bool] -or $data.activated_handoff -ne $gated -or
            ($data.result.exit_code -isnot [int] -and $data.result.exit_code -isnot [long]) -or $data.result.exit_code -ne $outcome -or
            $data.result.purpose_met -isnot [bool] -or $data.result.purpose_met -or $data.result.disposition -isnot [string] -or
            -not [string]::Equals($data.result.disposition,$disposition,[StringComparison]::Ordinal)) {throw 'Emergency result differs from the registered release.'}
        $timelyFault=$false
        if($null -ne $faultProof) {
            $fault=$faultProof.data
            $cut=Get-PrivateJobFaultCutoff $fault $worker $live.data $finished
            if($alarm.cutoff -gt $cut){throw 'An earlier private deadline was extended.'}
            $timelyFault=$fault.observed -le $alarm.observed
        }
        $independent=$liveFailure -and ($alarm.cutoff -le $live.data.started -or $timelyFault)
        if($closing -and $null -eq $terminal){throw 'Missing scientific return in closeout.'}
        if($liveFailure -and -not $independent -and $null -eq $terminal){throw 'Missing cause for the later emergency clock.'}
        if(-not $independent){$limit=[Math]::Min($finished,$alarm.observed)}
    }
    if($null -eq $terminal){return}
    if($null -eq $activation -or (-not $closing -and -not $liveFailure) -or
        -not (Test-PrivateWorkerReturn $terminal.data $worker $live.data $activation.data $limit)) {throw 'Worker return lies outside the registered host close.'}
    if($closing) {
        Assert-FinalFields $close.data @('started','transferred','end')
        if(-not (Is-Numeric $close.data.started) -or $close.data.started -ne $terminal.data.returned) {throw 'Closeout started at a different time from the scientific return.'}
    }
    if($ordinary) {
        if(-not (Is-Numeric $data.worker_return) -or $data.worker_return -ne $terminal.data.returned -or
            -not (Is-Numeric $close.data.transferred) -or $close.data.transferred -gt $finished -or
            -not (Is-Numeric $close.data.end) -or $close.data.end -ne $data.cutoff -or
            $data.observed_worker_exit -ne $terminal.data.result.exit_code -or
            -not [string]::Equals([FirstE1Attempt3JsonProof]::MemberToken($terminal.raw,'result'),[FirstE1Attempt3JsonProof]::MemberToken($finishProof.raw,'result'),[StringComparison]::Ordinal)) {throw 'Ordinary result, worker exit, transfer or finish time changed.'}
    }
}
function Get-PrivateJobFaultCutoff($value,$worker,$live,[double]$now) {
    $names=@($value.PSObject.Properties | ForEach-Object {$_.Name})
    foreach($name in @('registration_uuid','claim_sha256','worker_pid','kind','cutoff','observed','last_active','native_code')) {
        if($names -cnotcontains $name) {throw 'Missing registered private job field.'}
    }
    if ($names.Count -ne 8 -or $value.kind -isnot [string] -or
        $value.claim_sha256 -isnot [string] -or $value.registration_uuid -isnot [string] -or
        $value.claim_sha256 -cnotmatch '^[0-9a-f]{64}$' -or $value.registration_uuid -cnotmatch '^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$' -or
        ($value.worker_pid -isnot [int] -and $value.worker_pid -isnot [long]) -or $value.worker_pid -ne $worker.pid -or
        -not (Is-Numeric $value.cutoff) -or -not (Is-Numeric $value.observed) -or
        $value.cutoff -lt $live.started -or $value.cutoff -gt $live.end -or
        $value.cutoff -gt $value.observed -or $value.observed -gt $live.end -or $value.observed -gt $now) {throw 'Unverified private job cutoff.'}
    if ($value.kind -ceq 'job_closure_deadline') {
        if ($null -ne $value.native_code -or ($null -ne $value.last_active -and
            (($value.last_active -isnot [long] -and $value.last_active -isnot [int]) -or $value.last_active -le 0 -or $value.last_active -gt 4294967295))) {throw 'Invalid job active count.'}
    } elseif ($value.kind -ceq 'job_query_error') {
        if ($null -ne $value.last_active -or ($value.native_code -isnot [int] -and $value.native_code -isnot [long]) -or
            $value.native_code -lt 0 -or $value.native_code -gt 2147483647) {throw 'Invalid job query code.'}
    } elseif ($value.kind -cne 'census_deadline' -or $null -ne $value.native_code -or $null -ne $value.last_active) {
        throw 'Invalid job fault kind.'
    }
    return [double]$value.cutoff
}
function Confirm-StageTransfer($entry,[string]$name,[double]$previousStart,[double]$previousTransfer,
                              [double]$oldEnd,[double]$sample,[double]$budget,[double]$mainEnd,[double]$origin) {
    if ($entry.phase -cne $name -or -not (Is-Numeric $entry.started) -or -not (Is-Numeric $entry.transferred) -or
        -not (Is-Numeric $entry.end)) {throw 'Missing or nonnumeric witnessed stage time.'}
    $started=[double]$entry.started
    $transfer=[double]$entry.transferred
    if ($started -lt $previousStart -or $transfer -lt $started -or $transfer -lt $previousTransfer -or
        $transfer -ge $oldEnd -or $transfer -gt $sample -or $transfer -ge [double]$entry.end -or
        ($name -ceq 'preflight' -and $started -ne $origin) -or
        [double]$entry.end -ne [Math]::Min($mainEnd,($started+$budget))) {throw 'Invalid or late witnessed stage transition.'}
}
function Publish-OwnerStop([double]$failure,[double]$cut) {
    $target=Join-Path $batch 'owner_stop.json'
    Assert-Time $cut
    if ([IO.File]::Exists($target)) {
        $prior=(Event-Record 'owner_stop').data
        if (-not (Is-Numeric $prior.cutoff) -or $prior.cutoff -lt $origin -or $prior.cutoff -gt $failure) {
            throw 'Existing owner stop has a different or later failure time.'
        }
        return [double]$prior.cutoff
    }
    $stop=[ordered]@{registration_uuid=$claim.registration_uuid;claim_sha256=$regHash;cutoff=$failure}
    Publish-Control $target $utf8.GetBytes(($stop | ConvertTo-Json -Compress)+[char]10) $cut
    return $failure
}
function Check-Child([string]$file,[string]$image,[double]$cut) {
    Assert-Time $cut
    if (-not [IO.File]::Exists((Join-Path $batch ($file+'.json')))) {return}
    $r=(Event-Record $file).data
    $birth=[long]$r.started
    if ($birth -le 0 -or [int]$r.pid -le 0 -or [long]$r.owner_handle -le 0) {throw 'Private native object has incomplete identity.'}
    if (-not [FirstE1Attempt3Kernel]::StopRegistered([long]$r.owner_handle,[uint32]$r.pid,$birth,$image)) {throw 'Unverified native handle; inspect the host.'}
    Assert-Time $cut
}
function Stop-AvailableGenerations([hashtable]$seen,[double]$cut) {
    for ($j=1;$j -le 3;$j++) {
        $key='generation_'+$j
        if (-not $seen.ContainsKey($key) -and [IO.File]::Exists((Join-Path $batch ($key+'.json')))) {
            try {Check-Child $key 'AspenHysys.exe' $cut}
            finally {$seen[$key]=$true}
        }
    }
}
function Stop-RetainedSupervisor([double]$cut) {
    if ($null -eq $proc) {return}
    Assert-Time $cut
    if (-not $proc.HasExited) {$proc.Kill()}
    $remaining=[int][Math]::Max(0,[Math]::Floor(1000*($cut-(& $clock))))
    if (-not $proc.WaitForExit($remaining)) {throw 'Private supervisor exit is uncertain.'}
    $actual=[int]$proc.ExitCode
    Assert-Time $cut
    Write-Output ("Observed retained private supervisor exit "+$actual+".")
}
function Stop-AfterOwnerFault([double]$failure) {
    if ($null -eq $proc) {return}
    $privateCut=[Math]::Min($inclusiveEnd,$failure+120)
    if ($null -eq $batch) {
        # Without this owner's admission the supervisor cannot start its worker.
        Stop-RetainedSupervisor $privateCut
        return
    }
    $signalError=$null
    try {
        $failure=Publish-OwnerStop $failure $privateCut
        $privateCut=[Math]::Min($privateCut,$failure+120)
    } catch {
        $signalError=$_.Exception.Message
        Write-Warning 'Owner stop could not be published or verified.'
    }
    $ownedCut=[Math]::Min($privateCut,$failure+110)
    try {
        # Recheck only new registrations; the shutdown and monitoring clocks are shared.
        $seen=@{}
        while ((& $clock) -lt $ownedCut) {
            try {Stop-AvailableGenerations $seen $ownedCut}
            catch {Write-Warning 'Unverified generation left for inspection.'}
            if ($proc.HasExited) {break}
            $left=[int][Math]::Max(0,[Math]::Min(25,[Math]::Floor(1000*($ownedCut-(& $clock)))))
            $null=$proc.WaitForExit($left)
        }
    } finally {
        # The remaining 10 seconds are for the known private children only.
        try {Check-Child 'owner_worker' 'python.exe' $privateCut}
        finally {Stop-RetainedSupervisor $privateCut}
    }
    if ($null -ne $signalError) {throw ('Owner stop remains uncertain: '+$signalError)}
}
try {
    if ('FirstE1Attempt3Kernel' -as [type]) {throw 'The owner shell already contains first-E1 native bindings. Preserve the prior state.'}
    Add-Type -TypeDefinition @"
using System;
using System.ComponentModel;
using System.IO;
using System.Text;
using System.Runtime.InteropServices;
using Microsoft.Win32.SafeHandles;
// BEGIN E1A3 DIAGNOSTICS
public sealed class FirstE1Attempt3Diagnostics {
    private bool started, ended, sealedReader;
    private System.IO.Stream input;
    private System.Runtime.InteropServices.SafeHandle pipe;
    private readonly byte[] block=new byte[2048], line=new byte[256];
    private int count;
    private bool discard;
    [System.Runtime.InteropServices.DllImport("kernel32.dll",SetLastError=true)]
    private static extern bool PeekNamedPipe(System.Runtime.InteropServices.SafeHandle h,System.IntPtr data,uint length,
        System.IntPtr copied,out uint available,System.IntPtr left);
    [System.Runtime.InteropServices.DllImport("kernel32.dll",SetLastError=true)]
    private static extern bool ReadFile(System.Runtime.InteropServices.SafeHandle h,[System.Runtime.InteropServices.Out] byte[] data,
        uint length,out uint received,System.IntPtr overlapped);
    private string last = "unobserved", failure = "none", issue = "none";
    private static readonly System.Text.RegularExpressions.Regex checkPattern =
        new System.Text.RegularExpressions.Regex(@"\A(?:bootstrap|runtime|release|power|clock|archive|registered|marker\.(?:old|project)|legacy\.(?:claim|reservation)|history\.(?:controls|ticket|diagnosis)|attempt\.(?:claim|reservation|ticket)|census(?:\.(?:tasklist|job|entries|compare))?|study\.(?:manifest|attestation|identity|directory|inputs|lock|invocation|unspent)|reservation\.create|batch\.create|claim\.publish|private\.pipe|(?:owner|supervisor)\.identity|material\.(?:runtime|historical|planner|batch|reservation|output|release|attestation)\.(?:0|[1-9][0-9]{0,2}))\z");
    private static readonly System.Text.RegularExpressions.Regex causePattern =
        new System.Text.RegularExpressions.Regex(@"\A(?:none|refused|missing|sharing|denied|digest|deadline|malformed|io|unexpected|ac_off_or_unknown|live_process|unreadable_threads|disagreement|tasklist_error|aliased|exists|invalid_ticket|native_error|invalid_listing|job_closure_deadline|job_query_error)\z");
    private static readonly System.Text.RegularExpressions.Regex errorPattern =
        new System.Text.RegularExpressions.Regex(@"\A(?:none|HostError|OSError|PermissionError|FileNotFoundError|FileExistsError|ValueError|Deadline|RuntimeError|Exception|TimeoutExpired|JobAccountingDeadline|JobQueryError)\z");
    public static string Describe(string key) {
        switch(key) {
            case "material.release.0": return "images/cs4.png";
            case "material.release.1": return "logs/codex_work/reviews/first_e1_inputs/optim_settings.xlsx";
            case "material.release.2": return "runs/cs4_first_e1_run6/optim_settings.xlsx";
            case "material.release.3": return "runs/cs4_first_e1_run6/settings/bac153e8b6562b2daa8ec851f160c6d23badc8dfc21d76d8c3bd7ca1bad2223e.json";
            case "material.release.4": return "runs/cs4_first_e1_run6/settings_resolved.json";
            case "material.release.5": return "sketch2sim/__init__.py";
            case "material.release.6": return "sketch2sim/optim/__init__.py";
            case "material.release.7": return "sketch2sim/optim/basis_check.py";
            case "material.release.8": return "sketch2sim/optim/capex_costing.py";
            case "material.release.9": return "sketch2sim/optim/completion.py";
            case "material.release.10": return "sketch2sim/optim/completion_exec.py";
            case "material.release.11": return "sketch2sim/optim/completion_run.py";
            case "material.release.12": return "sketch2sim/optim/constraints.py";
            case "material.release.13": return "sketch2sim/optim/design_basis.py";
            case "material.release.14": return "sketch2sim/optim/economics.py";
            case "material.release.15": return "sketch2sim/optim/energy_co2e.py";
            case "material.release.16": return "sketch2sim/optim/engine/__init__.py";
            case "material.release.17": return "sketch2sim/optim/engine/acquisition.py";
            case "material.release.18": return "sketch2sim/optim/engine/backbone.py";
            case "material.release.19": return "sketch2sim/optim/engine/config.py";
            case "material.release.20": return "sketch2sim/optim/engine/designs.py";
            case "material.release.21": return "sketch2sim/optim/engine/feasibility.py";
            case "material.release.22": return "sketch2sim/optim/engine/hypervolume.py";
            case "material.release.23": return "sketch2sim/optim/engine/loop.py";
            case "material.release.24": return "sketch2sim/optim/engine/models.py";
            case "material.release.25": return "sketch2sim/optim/engine/record.py";
            case "material.release.26": return "sketch2sim/optim/engine/reference.py";
            case "material.release.27": return "sketch2sim/optim/engine/rows.py";
            case "material.release.28": return "sketch2sim/optim/engine/screening.py";
            case "material.release.29": return "sketch2sim/optim/engine/space.py";
            case "material.release.30": return "sketch2sim/optim/engine/trust_region.py";
            case "material.release.31": return "sketch2sim/optim/evaluator.py";
            case "material.release.32": return "sketch2sim/optim/gate.py";
            case "material.release.33": return "sketch2sim/optim/hysys/__init__.py";
            case "material.release.34": return "sketch2sim/optim/hysys/com_facts.py";
            case "material.release.35": return "sketch2sim/optim/hysys/processes.py";
            case "material.release.36": return "sketch2sim/optim/hysys/session.py";
            case "material.release.37": return "sketch2sim/optim/m2_driver.py";
            case "material.release.38": return "sketch2sim/optim/m2_first_e1_attestation.py";
            case "material.release.39": return "sketch2sim/optim/m2_first_e1_point.py";
            case "material.release.40": return "sketch2sim/optim/m2_invocation.py";
            case "material.release.41": return "sketch2sim/optim/m2_regression.py";
            case "material.release.42": return "sketch2sim/optim/m2_run3_evidence.py";
            case "material.release.43": return "sketch2sim/optim/m2_run4_evidence.py";
            case "material.release.44": return "sketch2sim/optim/m2_run6_evidence.py";
            case "material.release.45": return "sketch2sim/optim/metrics.py";
            case "material.release.46": return "sketch2sim/optim/metrics_engine.py";
            case "material.release.47": return "sketch2sim/optim/monitor.py";
            case "material.release.48": return "sketch2sim/optim/opex.py";
            case "material.release.49": return "sketch2sim/optim/reactor.py";
            case "material.release.50": return "sketch2sim/optim/recovery.py";
            case "material.release.51": return "sketch2sim/optim/register.py";
            case "material.release.52": return "sketch2sim/optim/run_folder.py";
            case "material.release.53": return "sketch2sim/optim/search_evidence.py";
            case "material.release.54": return "sketch2sim/optim/settings/__init__.py";
            case "material.release.55": return "sketch2sim/optim/settings/capex_inputs.py";
            case "material.release.56": return "sketch2sim/optim/settings/catalogue.py";
            case "material.release.57": return "sketch2sim/optim/settings/errors.py";
            case "material.release.58": return "sketch2sim/optim/settings/loader.py";
            case "material.release.59": return "sketch2sim/optim/settings/model.py";
            case "material.release.60": return "sketch2sim/optim/settings/workbook.py";
            case "material.release.61": return "sketch2sim/optim/sizing.py";
            case "material.release.62": return "sketch2sim/optim/spec_manifest.py";
            case "material.release.63": return "sketch2sim/optim/specification.py";
            case "material.release.64": return "sketch2sim/optim/specification_exec.py";
            case "material.release.65": return "sketch2sim/optim/variables.py";
            case "material.release.66": return "tests/optim/fixtures/cs4_inputs/variables.json";
            case "material.historical.0": return "Run 6 input case";
            case "material.historical.1": return "Run 6 input d0";
            case "material.historical.2": return "Run 6 input manifest";
            case "material.historical.3": return "Run 6 input completion";
            case "material.historical.4": return "Run 6 input basis";
            case "material.historical.5": return "Run 6 input register";
            case "material.historical.6": return "Run 6 input workbook";
            case "material.historical.7": return "Run 6 input registry";
            case "material.historical.8": return "Run 6 input oracle11";
            case "material.historical.9": return "Run 6 input oracle16";
            case "material.historical.10": return "Run 6 input oracle_record";
            case "material.historical.11": return "Run 6 input reference_working";
            case "material.historical.12": return "Run 6 input p16_source";
            case "material.historical.13": return "Run 6 input p16_journal";
            case "material.historical.14": return "Run 6 input run4_source";
            case "material.historical.15": return "Run 6 input run5_source";
            case "material.historical.16": return "Run 6 input r5_host";
            case "material.historical.17": return "Run 6 input session";
            case "material.historical.18": return "Run 6 input processes";
            case "material.historical.19": return "Run 6 input gate";
            case "material.historical.20": return "Run 6 input reactor";
            case "material.historical.21": return "Run 6 input basis_check";
            case "material.planner.0": return "archived Run 6 planning source gate";
            case "material.planner.1": return "archived Run 6 planning source reactor";
            case "material.planner.2": return "archived Run 6 planning source basis_check";
            case "material.planner.3": return "archived Run 6 planning source planner";
            case "material.planner.4": return "archived Run 6 planning source executor";
            case "material.runtime.0": return "replacement owner source";
            case "material.runtime.1": return "first E1 scientific source";
            case "material.runtime.2": return "frozen Run 6 host";
            case "material.runtime.3": return "frozen Run 6 science";
            case "material.runtime.4": return "project Python launcher";
            case "material.runtime.5": return "base Python interpreter";
            case "material.runtime.6": return "virtual environment configuration";
            case "material.batch.0": return "registered Run 6 batch directory";
            case "material.batch.1": return "registered Run 6 batch/activation_go.json";
            case "material.batch.2": return "registered Run 6 batch/activation_ready.json";
            case "material.batch.3": return "registered Run 6 batch/child_claim.json";
            case "material.batch.4": return "registered Run 6 batch/closeout.json";
            case "material.batch.5": return "registered Run 6 batch/consumed_sources.json";
            case "material.batch.6": return "registered Run 6 batch/host_finish.json";
            case "material.batch.7": return "registered Run 6 batch/measurement.json";
            case "material.batch.8": return "registered Run 6 batch/owner_commit_58997474_4537deaad0b0a2179292eeb5993e6cc1b4c6a7d9424d873e222cedca80170fbc.receipt";
            case "material.batch.9": return "registered Run 6 batch/owner_exit.json";
            case "material.batch.10": return "registered Run 6 batch/postflight_started.json";
            case "material.batch.11": return "registered Run 6 batch/preflight.json";
            case "material.batch.12": return "registered Run 6 batch/producer_report.json";
            case "material.batch.13": return "registered Run 6 batch/publication_observation.json";
            case "material.batch.14": return "registered Run 6 batch/registration.json";
            case "material.batch.15": return "registered Run 6 batch/reopened_report.json";
            case "material.batch.16": return "registered Run 6 batch/returned_baseline.json";
            case "material.batch.17": return "registered Run 6 batch/returned_close_producer.json";
            case "material.batch.18": return "registered Run 6 batch/returned_close_reopened.json";
            case "material.batch.19": return "registered Run 6 batch/returned_d0_recheck.json";
            case "material.batch.20": return "registered Run 6 batch/returned_hot.json";
            case "material.batch.21": return "registered Run 6 batch/returned_open_producer.json";
            case "material.batch.22": return "registered Run 6 batch/returned_open_reopened.json";
            case "material.batch.23": return "registered Run 6 batch/returned_persistence_copy.json";
            case "material.batch.24": return "registered Run 6 batch/returned_producer.json";
            case "material.batch.25": return "registered Run 6 batch/returned_producer_c31.json";
            case "material.batch.26": return "registered Run 6 batch/returned_producer_endpoint.json";
            case "material.batch.27": return "registered Run 6 batch/returned_producer_evidence.json";
            case "material.batch.28": return "registered Run 6 batch/returned_quit.json";
            case "material.batch.29": return "registered Run 6 batch/returned_reopen_c31.json";
            case "material.batch.30": return "registered Run 6 batch/returned_reopen_controls.json";
            case "material.batch.31": return "registered Run 6 batch/returned_reopen_endpoint.json";
            case "material.batch.32": return "registered Run 6 batch/returned_reopen_evidence.json";
            case "material.batch.33": return "registered Run 6 batch/returned_reopened.json";
            case "material.batch.34": return "registered Run 6 batch/returned_return.json";
            case "material.batch.35": return "registered Run 6 batch/returned_startup.json";
            case "material.batch.36": return "registered Run 6 batch/run6.jsonl";
            case "material.batch.37": return "registered Run 6 batch/stage_baseline.json";
            case "material.batch.38": return "registered Run 6 batch/stage_close_producer.json";
            case "material.batch.39": return "registered Run 6 batch/stage_close_reopened.json";
            case "material.batch.40": return "registered Run 6 batch/stage_d0_recheck.json";
            case "material.batch.41": return "registered Run 6 batch/stage_hot.json";
            case "material.batch.42": return "registered Run 6 batch/stage_open_producer.json";
            case "material.batch.43": return "registered Run 6 batch/stage_open_reopened.json";
            case "material.batch.44": return "registered Run 6 batch/stage_persistence_copy.json";
            case "material.batch.45": return "registered Run 6 batch/stage_producer.json";
            case "material.batch.46": return "registered Run 6 batch/stage_producer_c31.json";
            case "material.batch.47": return "registered Run 6 batch/stage_producer_endpoint.json";
            case "material.batch.48": return "registered Run 6 batch/stage_producer_evidence.json";
            case "material.batch.49": return "registered Run 6 batch/stage_quit.json";
            case "material.batch.50": return "registered Run 6 batch/stage_reopen_c31.json";
            case "material.batch.51": return "registered Run 6 batch/stage_reopen_controls.json";
            case "material.batch.52": return "registered Run 6 batch/stage_reopen_endpoint.json";
            case "material.batch.53": return "registered Run 6 batch/stage_reopen_evidence.json";
            case "material.batch.54": return "registered Run 6 batch/stage_reopened.json";
            case "material.batch.55": return "registered Run 6 batch/stage_return.json";
            case "material.batch.56": return "registered Run 6 batch/stage_startup.json";
            case "material.batch.57": return "registered Run 6 batch/stderr.txt";
            case "material.batch.58": return "registered Run 6 batch/stdout.txt";
            case "material.batch.59": return "registered Run 6 batch/verified_closeout.json";
            case "material.batch.999": return "unregistered extra in Run 6 batch";
            case "material.reservation.0": return "registered Run 6 reservation directory";
            case "material.reservation.1": return "registered Run 6 reservation/d0_copy.hsc";
            case "material.reservation.2": return "registered Run 6 reservation/persistence";
            case "material.reservation.3": return "registered Run 6 reservation/probe16_reference.json";
            case "material.reservation.4": return "registered Run 6 reservation/registered_sources";
            case "material.reservation.999": return "unregistered extra in Run 6 reservation";
            case "material.output.0": return "producer_report.json";
            case "material.output.1": return "reopened_report.json";
            case "material.output.2": return "d1_record.json";
            case "material.output.3": return "gate_record.json";
            case "material.output.4": return "match_report.json";
            case "material.output.5": return "spec_manifest.json";
            case "material.output.6": return "accepted base.hsc";
            case "material.historical.999": return "Run 6 claim";
            case "material.output.999": return "persistence/reopen_check.hsc";
            case "material.attestation.0": return "inputs/base_attestation.json";
            default: return key;
        }
    }
    public string LastCheck {get {return last;}}
    public string Failure {get {return failure;}}
    public string Issue {get {return issue;}}
    private long lastActive=-1;
    public long LastActive {get {return lastActive;}}
    public bool Ended {get {return ended;}}
    public bool Started {get {return started;}}
    public bool Sealed {get {return sealedReader;}}
    public bool HandleOpen {get {return pipe!=null && !pipe.IsClosed;}}
    public void Start(System.IO.Stream stream) {
        if(started || sealedReader) throw new System.InvalidOperationException("Duplicate diagnostic attachment.");
        input=stream;
        try {
            if(stream==null || !stream.CanRead) throw new System.InvalidOperationException();
            var property=stream.GetType().GetProperty("SafeFileHandle") ?? stream.GetType().GetProperty("SafePipeHandle");
            if(property!=null) pipe=property.GetValue(stream,null) as System.Runtime.InteropServices.SafeHandle;
            if(pipe==null || pipe.IsClosed || pipe.IsInvalid) throw new System.InvalidOperationException();
            started=true;
        } catch {issue="read_error";Seal();throw new System.InvalidOperationException("Diagnostic pipe unavailable.");}
    }
    private void Frame() {
        string[] p=System.Text.Encoding.ASCII.GetString(line,0,count).Split('|');
        int code;
        uint observedCount;
        if(p.Length==4 && p[0]=="E1A3" && p[1]=="last_active" && p[2]=="census.job" && last=="census.job" && failure=="none" &&
           uint.TryParse(p[3],System.Globalization.NumberStyles.None,System.Globalization.CultureInfo.InvariantCulture,out observedCount) && observedCount>0) {
            lastActive=observedCount; return;
        }
        if(p.Length!=6 || p[0]!="E1A3" || !checkPattern.IsMatch(p[2]) || !causePattern.IsMatch(p[3]) || !errorPattern.IsMatch(p[4]) ||
           !int.TryParse(p[5],System.Globalization.NumberStyles.None,System.Globalization.CultureInfo.InvariantCulture,out code)) return;
        if(p[1]=="begin" && p[3]=="none" && p[4]=="none" && code==0 && failure=="none") {last=p[2];lastActive=-1;}
        if(p[1]=="failed" && p[3]!="none" && p[4]!="none" && failure=="none" && last==p[2]) {
            failure=p[3]+"/"+p[4]+"/"+code.ToString(System.Globalization.CultureInfo.InvariantCulture);
        }
    }
    private void FinishRead(int error) {
        if(error==109 || error==232 || error==233) {if(count!=0 || discard) issue="incomplete_line";}
        else {issue="read_error";}
        ended=true;
    }
    public void Poll() {
        // This is the sole consumer. Read only bytes already present in the
        // anonymous pipe. A full poll is capped at 32 KiB even if a writer floods it.
        if(sealedReader || ended || !started) return;
        try {
            for(int chunk=0;chunk<16;chunk++) {
                uint available, received;
                if(!PeekNamedPipe(pipe,System.IntPtr.Zero,0,System.IntPtr.Zero,out available,System.IntPtr.Zero)) {
                    FinishRead(System.Runtime.InteropServices.Marshal.GetLastWin32Error()); return;
                }
                if(available==0) return;
                uint length=System.Math.Min(available,(uint)block.Length);
                if(!ReadFile(pipe,block,length,out received,System.IntPtr.Zero)) {
                    FinishRead(System.Runtime.InteropServices.Marshal.GetLastWin32Error()); return;
                }
                if(received==0) return;
                for(int i=0;i<(int)received;i++) {
                    byte b=block[i];
                    if(b==10){if(!discard) Frame();count=0;discard=false;}
                    else if(!discard){if(b<32 || b>126 || count==line.Length) discard=true;else line[count++]=b;}
                }
            }
        } catch(System.Exception) {FinishRead(-1);}
    }
    public void Seal() {
        if(sealedReader) return;
        sealedReader=true;
        try {if(input!=null) input.Dispose();} catch {issue="close_error";}
        try {if(pipe!=null && !pipe.IsClosed) pipe.Dispose();} catch {issue="close_error";}
    }
}
// END E1A3 DIAGNOSTICS
// BEGIN E1A3 JSON PROOF
public sealed class FirstE1Attempt3JsonProof {
    // ConvertFrom-Json may merge duplicate members or accept an invalid token.
    // Check the original UTF-8-decoded event before PowerShell converts its values.
    private sealed class Layer {
        public readonly bool Object;
        public readonly System.Collections.Generic.HashSet<string> Names;
        public bool First=true, AfterValue=false;
        public Layer(bool obj) {
            Object=obj;
            if(obj) Names=new System.Collections.Generic.HashSet<string>(System.StringComparer.OrdinalIgnoreCase);
        }
    }
    private static readonly System.Text.RegularExpressions.Regex Number =
        new System.Text.RegularExpressions.Regex(@"\G-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?");
    private readonly string text, member;
    private int at, memberStart=-1, memberEnd=-1;
    private FirstE1Attempt3JsonProof(string input,string memberName=null) {text=input;member=memberName;}
    private void Space() {
        while(at<text.Length && (text[at]==' ' || text[at]=='\n' || text[at]=='\r' || text[at]=='\t')) at++;
    }
    private bool Take(char c) {
        if(at>=text.Length || text[at]!=c) return false;
        at++;return true;
    }
    private string StringToken(bool retain) {
        if(!Take('"')) throw new System.FormatException();
        var decoded=retain ? new System.Text.StringBuilder() : null;
        while(at<text.Length) {
            char c=text[at++];
            if(c=='"') return retain ? decoded.ToString() : null;
            if(c<' ') throw new System.FormatException();
            if(c=='\\') {
                if(at>=text.Length) throw new System.FormatException();
                char escape=text[at++];
                switch(escape) {
                    case '"': case '\\': case '/': c=escape; break;
                    case 'b': c='\b'; break; case 'f': c='\f'; break; case 'n': c='\n'; break;
                    case 'r': c='\r'; break; case 't': c='\t'; break;
                    case 'u':
                        int value=0;
                        for(int i=0;i<4;i++) {
                            if(at>=text.Length) throw new System.FormatException();
                            char h=text[at++];
                            int digit=h>='0'&&h<='9' ? h-'0' : h>='a'&&h<='f' ? h-'a'+10 : h>='A'&&h<='F' ? h-'A'+10 : -1;
                            if(digit<0) throw new System.FormatException();
                            value=(value<<4)+digit;
                        }
                        c=(char)value; break;
                    default: throw new System.FormatException();
                }
            }
            if(retain) decoded.Append(c);
        }
        throw new System.FormatException();
    }
    private bool Document() {
        var levels=new System.Collections.Generic.Stack<Layer>();
        Space();if(!Take('{')) return false;levels.Push(new Layer(true));
        while(levels.Count>0) {
            Layer parent=levels.Peek();
            char close=parent.Object ? '}' : ']';
            if(levels.Count==1 && memberStart>=0 && memberEnd<0) memberEnd=at;
            Space();
            if(parent.AfterValue) {
                if(Take(close)) {levels.Pop();continue;}
                if(!Take(',')) return false;
                Space();
            } else if(parent.First && Take(close)) {levels.Pop();continue;}
            if(parent.Object) {
                string name=StringToken(true);
                if(!parent.Names.Add(name)) return false;
                Space();if(!Take(':')) return false;Space();
                if(levels.Count==1 && string.Equals(name,member,System.StringComparison.Ordinal)) memberStart=at;
            }
            parent.AfterValue=true;parent.First=false;
            if(Take('{')) {levels.Push(new Layer(true));continue;}
            if(Take('[')) {levels.Push(new Layer(false));continue;}
            if(at>=text.Length) return false;
            if(text[at]=='"') {StringToken(false);continue;}
            char first=text[at];string word=(first=='t' ? "true" : first=='f' ? "false" : first=='n' ? "null" : null);
            if(word!=null) {
                if(text.Length-at<word.Length || string.CompareOrdinal(text,at,word,0,word.Length)!=0) return false;
                at+=word.Length;continue;
            }
            var match=Number.Match(text,at);
            if(!match.Success || match.Index!=at) return false;
            string numeric=match.Value;
            if(numeric.IndexOfAny(new char[]{'.','e','E'})>=0) {
                double value;
                if(!double.TryParse(numeric,System.Globalization.NumberStyles.Float,System.Globalization.CultureInfo.InvariantCulture,out value)
                    || double.IsNaN(value) || double.IsInfinity(value)) return false;
            } else if(numeric.Length-(numeric[0]=='-' ? 1 : 0)>4300) {return false;}
            at+=match.Length;
        }
        Space();return at==text.Length;
    }
    // Both registered Python producers emit the scientific result with the same
    // deterministic JSON writer. Compare these two held member tokens byte-for-byte.
    public static string MemberToken(string input,string name) {
        if(input==null) throw new System.FormatException();
        var doc=new FirstE1Attempt3JsonProof(input,name);
        if(!doc.Document() || doc.memberStart<0 || doc.memberEnd<=doc.memberStart) throw new System.FormatException();
        return input.Substring(doc.memberStart,doc.memberEnd-doc.memberStart);
    }
    public static bool IsObjectDocument(string input) {
        if(input==null) return false;
        try {return new FirstE1Attempt3JsonProof(input).Document();}
        catch(System.FormatException) {return false;}
    }
}
// END E1A3 JSON PROOF
public static class FirstE1Attempt3Kernel {
  [StructLayout(LayoutKind.Sequential)] private struct FileId { public ulong volume, low, high; }
  [DllImport("kernel32.dll",SetLastError=true)] private static extern bool GetFileInformationByHandleEx(SafeFileHandle h,int c,out FileId id,uint size);
  [DllImport("kernel32.dll",SetLastError=true)] private static extern bool SetFileInformationByHandle(SafeFileHandle h,int c,ref byte disp,uint len);
  [DllImport("kernel32.dll",SetLastError=true,CharSet=CharSet.Unicode)] private static extern SafeFileHandle CreateFileW(string p,uint access,uint share,IntPtr sa,uint kind,uint flags,IntPtr temp);
  [DllImport("kernel32.dll")] private static extern uint GetProcessId(IntPtr h);
  [DllImport("kernel32.dll")] private static extern bool GetProcessTimes(IntPtr h,out long birth,out long exit,out long k,out long u);
  [DllImport("kernel32.dll",CharSet=CharSet.Unicode)] private static extern bool QueryFullProcessImageNameW(IntPtr h,uint flags,StringBuilder path,ref int size);
  [DllImport("kernel32.dll")] private static extern uint WaitForSingleObject(IntPtr h,uint ms);
  [DllImport("kernel32.dll")] private static extern bool TerminateProcess(IntPtr h,uint code);
  [DllImport("kernel32.dll")] private static extern bool GetExitCodeProcess(IntPtr h,out uint code);
  [DllImport("kernel32.dll")] private static extern bool CloseHandle(IntPtr h);
  public static string Id(SafeFileHandle h) {
    FileId id; if(!GetFileInformationByHandleEx(h,18,out id,24)) throw new Win32Exception();
    return id.volume.ToString("x16")+":"+id.high.ToString("x16")+id.low.ToString("x16");
  }
  private static bool Matches(IntPtr h,uint pid,long birth,string image) {
    long first,end,k,u;var p=new StringBuilder(32768);int size=p.Capacity;
    return GetProcessId(h)==pid && GetProcessTimes(h,out first,out end,out k,out u) && first==birth &&
           QueryFullProcessImageNameW(h,0,p,ref size) && String.Equals(Path.GetFileName(p.ToString()),image,StringComparison.OrdinalIgnoreCase);
  }
  public static long EndedCode(long value,uint pid,long birth,string image) {
    var h=new IntPtr(value);uint code;
    if(!Matches(h,pid,birth,image) || WaitForSingleObject(h,0)!=0 || !GetExitCodeProcess(h,out code)) return -1;
    return (long)code;
  }
  public static void CloseRegistered(long value,uint pid,long birth,string image) {
    var h=new IntPtr(value);if(Matches(h,pid,birth,image)) CloseHandle(h);
  }
  public static bool StopRegistered(long value,uint pid,long birth,string image) {
    var h=new IntPtr(value);if(!Matches(h,pid,birth,image)) return false;
    uint state=WaitForSingleObject(h,0); return state==0 || (state==258 && TerminateProcess(h,29));
  }
  public static SafeFileHandle OpenMarker(string path) {
    var h=CreateFileW(path,0x80010000,1,IntPtr.Zero,3,0,IntPtr.Zero);
    if(h.IsInvalid) throw new Win32Exception(); return h;
  }
  public static void DeleteMarker(SafeFileHandle h) {
    byte d=1; if(!SetFileInformationByHandle(h,4,ref d,1)) throw new Win32Exception();
  }
}
"@
    Confirm-OwnerPreflight $absenceGuards $runtimeGuards ([ref]$ownerStage) ([ref]$ownerCause)
    $salt=[byte[]]::new(32)
    $rng=[Security.Cryptography.RandomNumberGenerator]::Create()
    try {$rng.GetBytes($salt)} finally {$rng.Dispose()}
    $token=& $hex $salt
    $ownerHash=& $hex $sha.ComputeHash([Text.Encoding]::ASCII.GetBytes($token))
    $pinfo=[Diagnostics.ProcessStartInfo]::new()
    $pinfo.FileName=$base
    $pinfo.WorkingDirectory=$root
    $pinfo.UseShellExecute=$false
    $pinfo.CreateNoWindow=$true
    $pinfo.RedirectStandardInput=$true
    Enable-DiagnosticPipe $pinfo
    $reader=[FirstE1Attempt3Diagnostics]::new()
    $pinfo.EnvironmentVariables['__PYVENV_LAUNCHER__']=$python
    $originText=$origin.ToString('R',[Globalization.CultureInfo]::InvariantCulture)
    $pinfo.Arguments='-I -B -X utf8 "'+$hostPath+'" --supervise '+$scriptPin+' '+$hostPin+' '+$originText
    Assert-Time $end
    $ownerStage='publishing the separate one-use preflight ticket'
    $ticket=[ordered]@{attempt='first-e1-run6-attempt3';role='owner-preflight';host_sha256=$hostPin;script_sha256=$scriptPin;owner_pid=$PID;owner_sha256=$ownerHash;origin=$originText}
    Publish-Control $ticketPath $utf8.GetBytes(($ticket | ConvertTo-Json -Compress)+[char]10) $end
    $ticketMade=$true
    $ownerStage='private supervisor start'
    $proc=[Diagnostics.Process]::Start($pinfo)
    $ownerStage='private diagnostic pipe attachment'
    Connect-DiagnosticPipe $reader $proc
    $ownerStage='private supervisor registration'
    $pipeBytes=[Text.Encoding]::ASCII.GetBytes($token+[char]10)
    $proc.StandardInput.BaseStream.Write($pipeBytes,0,$pipeBytes.Length);$proc.StandardInput.BaseStream.Flush();$proc.StandardInput.Close()
    $exitSeen=$false
    $handledGenerations=@{}
    $workerStopped=$false
    $jobFaultSeen=$false
    $emergencySeen=$false
    $workerReturnSeen=$false
    $witnessedReturnTime=$null
    $emergencyObserved=$null
    $liveWitness=$null
    $workerWitness=$null
    $stopPublished=$false
    $previousStart=$origin
    $previousTransfer=$origin
    do {
        $reader.Poll()
        if ($null -eq $claim -and [IO.File]::Exists($reg)) {
            $registered=Read-Proof $reg
            $regHash=$registered.hash
            $claim=$registered.data
            if ($claim.attempt -cne 'first-e1-run6-attempt3' -or $claim.profile -cne 'cs4-first-e1-run6-v1' -or $claim.registration_uuid -cnotmatch '^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$' -or
                $claim.owner_sha256 -cne $ownerHash -or $claim.owner_pid -ne $PID -or $claim.supervisor_pid -ne $proc.Id -or
                $claim.host_sha256 -cne $hostPin -or $claim.script_sha256 -cne $scriptPin -or
                $claim.started_monotonic -ne $origin -or $claim.inclusive_limit_s -ne 8809) {throw 'Registration differs from this paste.'}
            $candidateBatch=[string]$claim.log_dir
            $leaf=[IO.Path]::GetFileName($candidateBatch)
            if ($leaf -cnotmatch '^x2_first_e1_attempt3_[0-9]{8}T[0-9]{9}$' -or $candidateBatch -cne (Join-Path $nativeRoot $leaf)) {throw 'Unexpected registration directory.'}
            Test-Plain $candidateBatch
            $batch=$candidateBatch
            $admission=[ordered]@{registration_uuid=$claim.registration_uuid;claim_sha256=$regHash;owner_pid=$PID;supervisor_pid=$proc.Id}
            Assert-Time $end
            Publish-Control (Join-Path $batch 'owner_admitted.json') $utf8.GetBytes(($admission | ConvertTo-Json -Compress)+[char]10) $end
        }
        if ($null -ne $batch) {
            while ($stage -lt $phases.Count -and [IO.File]::Exists((Join-Path $batch ('phase_'+$phases[$stage]+'.json')))) {
                $entry=(Event-Record ('phase_'+$phases[$stage])).data
                Confirm-StageTransfer $entry $phases[$stage] $previousStart $previousTransfer $end (& $clock) $budgets[$stage] $mainEnd $origin
                $previousStart=[double]$entry.started
                $previousTransfer=[double]$entry.transferred
                $end=[double]$entry.end
                $stage++
            }
            if (-not $jobFaultSeen -and (Test-Marker (Join-Path $batch 'job_fault.json'))) {
                $jobFaultSeen=$true
                $liveFault=(Event-Record 'phase_live').data
                try {
                    if (Test-Marker (Join-Path $batch 'job_fault.json.pending')) {throw 'Ambiguous private job-fault publication.'}
                    $cut=Get-PrivateJobFaultCutoff (Event-Record 'job_fault').data (Event-Record 'owner_worker').data $liveFault (& $clock)
                } catch {
                    $prior=if ($null -eq $firstFailure) {$end} else {$firstFailure}
                    $firstFailure=[Math]::Min($prior,[double]$liveFault.started)
                    throw
                }
                if ($null -eq $firstFailure -or $cut -lt $firstFailure) {$firstFailure=$cut}
            }
            if (-not $emergencySeen -and (Test-Marker (Join-Path $batch 'emergency.json'))) {
                $e=(Event-Record 'emergency').data
                if (-not (Is-Numeric $e.cutoff) -or -not (Is-Numeric $e.observed) -or
                    $e.cutoff -lt $origin -or $e.cutoff -gt $e.observed -or $e.observed -gt (& $clock) -or $e.cutoff -gt $end) {throw 'Invalid emergency origin.'}
                $emergencyObserved=[double]$e.observed
                if ($workerReturnSeen -and $witnessedReturnTime -gt $emergencyObserved) {$workerReturnSeen=$false}
                $emergencySeen=$true
                if ($null -eq $firstFailure -or $e.cutoff -lt $firstFailure) {$firstFailure=[double]$e.cutoff}
            }
            # The ordinary owner already samples the supervisor and its deadline.
            # Reconcile the private evidence on that signal, with no new live OS census.
            if ($stage -ge 5 -and -not $jobFaultSeen -and -not $workerReturnSeen -and
                ($exitSeen -or $emergencySeen -or $null -ne $firstFailure -or (& $clock) -ge $end)) {
                if ($null -eq $liveWitness) {$liveWitness=(Event-Record 'phase_live').data}
                if ($null -eq $workerWitness) {$workerWitness=(Event-Record 'owner_worker').data}
                $authenticated=$false
                if ((Test-Marker (Join-Path $batch 'live_return.json')) -and -not (Test-Marker (Join-Path $batch 'live_return.json.pending'))) {
                    try {
                        if (Test-Marker (Join-Path $batch 'activation_go.json.pending')) {throw 'Unfinished registered worker activation.'}
                        $returnRecord=(Event-Record 'live_return').data
                        $activation=(Event-Record 'activation_go').data
                        $observedReturn=& $clock
                        if ($null -ne $emergencyObserved -and ($null -eq $firstFailure -or $firstFailure -gt $liveWitness.started)) {
                            $observedReturn=[Math]::Min($observedReturn,$emergencyObserved)
                        }
                        $authenticated=Test-PrivateWorkerReturn $returnRecord $workerWitness $liveWitness $activation $observedReturn
                        if ($authenticated) {$witnessedReturnTime=[double]$returnRecord.returned}
                    } catch {$authenticated=$false}
                    if (-not $authenticated) {
                        if ($null -eq $firstFailure -or $liveWitness.started -lt $firstFailure) {$firstFailure=[double]$liveWitness.started}
                        throw 'Unverified terminal worker disposition.'
                    }
                }
                if ($authenticated) {$workerReturnSeen=$true}
                else {
                    if ($null -eq $firstFailure -or $liveWitness.started -lt $firstFailure) {$firstFailure=[double]$liveWitness.started}
                }
            }
        }
        $now=& $clock
        if ($now -ge $end -and ($null -eq $firstFailure -or $end -lt $firstFailure)) {$firstFailure=$end}
        if ($null -ne $firstFailure) {
            if ($null -eq $batch) {
                throw "Registration was never admitted. Reap the retained supervisor."
            }
            if (-not $stopPublished) {
                $firstFailure=Publish-OwnerStop $firstFailure ([Math]::Min($inclusiveEnd,$firstFailure+120))
                $stopPublished=$true
            }
            $tail=[Math]::Min($inclusiveEnd,($firstFailure+250))
            if ($null -ne $batch -and $now -lt ($firstFailure+110)) {
                Stop-AvailableGenerations $handledGenerations ($firstFailure+110)
            }
            if ($null -ne $batch -and -not $workerStopped -and $now -ge ($firstFailure+110) -and $now -lt ($firstFailure+120)) {
                Check-Child 'owner_worker' 'python.exe' ($firstFailure+120)
                $workerStopped=$true
                if (-not [IO.File]::Exists((Join-Path $batch "private_reaped.json")) -and -not $proc.HasExited) {
                    $proc.Kill()
                    $left=[int][Math]::Max(0,[Math]::Floor(1000*($firstFailure+120-(& $clock))))
                    if (-not $proc.WaitForExit($left)) {throw "Private supervisor reaping is uncertain."}
                    throw "No matching worker/supervisor closure. Inspect this host."
                }
            }
            if ($now -ge $tail) {
                throw 'Emergency closure was not observed before the shared deadline.'
            }
        }
        if ($exitSeen) {break}
        if ($proc.WaitForExit(25)) {$observed=& $clock;$utcExit=[datetime]::UtcNow;$exitSeen=$true}
    } while ($true)
    $code=[int]$proc.ExitCode
    if ($null -ne $batch -and (Test-Marker (Join-Path $batch 'job_fault.json.pending'))) {throw 'Unfinished worker job-fault record.'}
    $reader.Poll()
    $registrationState=Get-WitnessedRegistration
    if ($registrationState -cne 'owner_admission_observed') {
        # The reader is already running. Never block waiting for an inherited
        # writer to close. Allow only the original preflight window to witness EOF.
        # The existing 25 ms owner poll is the maximum additional drain observation.
        # A descendant holding stderr open cannot consume the rest of the stage.
        $drainEnd=[Math]::Min($end,$observed+0.025)
        while (-not $reader.Ended -and $reader.Failure -ceq 'none' -and (& $clock) -lt $drainEnd) {
            $reader.Poll()
            if (-not $reader.Ended -and $reader.Failure -ceq 'none' -and (& $clock) -lt $drainEnd) {[Threading.Thread]::Sleep(1)}
        }
        Seal-DiagnosticPipe $reader
        throw "Host exit $code before a complete registered publication."
    }
    Seal-DiagnosticPipe $reader
    "First E1 supervisor exit $code. Registered log $batch."
    if ([IO.File]::Exists((Join-Path $batch 'closeout_uncertain.json'))) {throw 'Host shutdown is uncertain.'}
    $finish=Event-Record 'host_finish'
    $data=$finish.data
    $closingAlarm=$null
    if ($data.mode -ceq 'ordinary') {
        $bound=$end
        if ($null -ne $firstFailure -or $jobFaultSeen -or $stage -ne 6 -or $data.cutoff -ne $bound -or $data.observed_worker_exit -ne $code -or
            ($data.result.purpose_met -isnot [bool]) -or $data.result.purpose_met -ne ($code -eq 0)) {throw 'Wrong ordinary closeout or late observation.'}
    } elseif ($data.mode -ceq 'emergency') {
        $e=(Event-Record 'emergency').data
        $closingAlarm=$e
        $bound=[Math]::Min($inclusiveEnd,([double]$e.cutoff+250))
        if ($null -eq $data.observed_worker_exit -or $data.cutoff -ne $bound -or $code -notin @(27,28) -or $data.result.purpose_met -ne $false -or $e.cutoff -ne $data.earliest_failure -or
            ($null -ne $firstFailure -and $e.cutoff -gt $firstFailure)) {throw 'Wrong emergency closeout.'}
    } else {throw 'Missing host closure disposition.'}
    if ($data.result.exit_code -ne $code -or -not (Test-FinalClearCensus $data.observed_host_after) -or
        -not (Is-Numeric $data.finished_monotonic) -or
        $data.finished_monotonic -lt $origin -or $data.finished_monotonic -gt $observed -or
        $observed -ge $bound -or $observed -ge $inclusiveEnd) {throw 'Exit, final census or observation deadline differs.'}
    $worker=(Event-Record 'owner_worker').data
    $workerCode=[FirstE1Attempt3Kernel]::EndedCode([long]$worker.owner_handle,[uint32]$worker.pid,[long]$worker.started,'python.exe')
    if ($workerCode -lt 0 -or $workerCode -ne $data.observed_worker_exit) {throw 'The owner did not observe the exact private worker exit.'}
    Assert-Time $bound
    Confirm-FinalWorkerReturn $finish $worker $closingAlarm $jobFaultSeen $phases[$stage-1]
    Assert-Time $bound
    $generationCount=0
    $endedObjects=@()
    for ($j=1;$j -le 3;$j++) {
        if ([IO.File]::Exists((Join-Path $batch ('generation_'+$j+'.json')))) {
            $gen=(Event-Record ('generation_'+$j)).data
            $generationExit=[FirstE1Attempt3Kernel]::EndedCode([long]$gen.owner_handle,[uint32]$gen.pid,[long]$gen.started,'AspenHysys.exe')
            if ($gen.sequence -ne $j -or $generationExit -lt 0) {throw 'The owner did not observe a registered Aspen generation end.'}
            $endedObjects+=@{sequence=$j;pid=$gen.pid;started=$gen.started;actual_exit=$generationExit}
            $generationCount++
        }
    }
    if ($data.generations -ne $generationCount) {throw 'Owner and supervisor generation counts differ.'}
    Assert-Time $bound
    if ((Read-Proof (Join-Path $batch 'registration.json')).hash -cne $regHash -or
        (Read-Proof (Join-Path $reservation 'registration.json')).hash -cne $regHash) {throw 'Matching registration copies required.'}
    $sample=& $clock
    $sampleUtc=[datetime]::UtcNow
    $elapsed=$observed-$origin;$atSample=$sample-$origin
    if ([Math]::Abs(($utcExit-$firstUtc).TotalSeconds-$elapsed) -ge 1 -or [Math]::Abs(($sampleUtc-$firstUtc).TotalSeconds-$atSample) -ge 1) {throw 'Owner UTC and stopwatch disagree.'}
    $receipt=[ordered]@{registration_uuid=$claim.registration_uuid;claim_sha256=$regHash;host_finish_sha256=$finish.hash;
        actual_supervisor_exit=$code;actual_worker_exit=$workerCode;worker_pid=$worker.pid;worker_started=$worker.started;ended_objects=$endedObjects;ended_generations=$generationCount;started_monotonic=$origin;origin_utc_ticks=$firstUtc.Ticks;exit_utc_ticks=$utcExit.Ticks;
        sample_utc_ticks=$sampleUtc.Ticks;exit_elapsed_s=$elapsed;sample_elapsed_s=$atSample;operating_cutoff=$bound;inclusive_limit_s=8809}
    $body=$utf8.GetBytes(($receipt | ConvertTo-Json -Depth 5 -Compress)+[char]10)
    $receiptFile=Join-Path $batch 'owner_exit.json'
    Write-New $receiptFile $body
    $owner=Read-Proof $receiptFile
    if ($owner.hash -cne (& $hex $sha.ComputeHash($body))) {throw 'Owner exit receipt differs.'}
    Assert-Time $bound
    $micros=[long][Math]::Ceiling(1000000*((& $clock)-$origin))
    if ([IO.Directory]::GetFileSystemEntries($batch,'owner_commit_*').Length -ne 0) {throw 'A prior owner publication exists.'}
    $name=('owner_commit_{0}_{1}.receipt' -f $micros,$owner.hash)
    $commit=Join-Path $batch $name
    $created=[IO.File]::Open($commit,[IO.FileMode]::CreateNew,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)
    try {$id=[FirstE1Attempt3Kernel]::Id($created.SafeFileHandle)} finally {$created.Dispose()}
    $seen=[IO.File]::OpenRead($commit);$held.Add($seen)
    if ($seen.Length -ne 0 -or [FirstE1Attempt3Kernel]::Id($seen.SafeFileHandle) -cne $id -or
        [IO.Directory]::GetFileSystemEntries($batch,'owner_commit_*').Length -ne 1) {throw 'Closed publication identity or uniqueness failed.'}
    $birth=[IO.File]::GetCreationTimeUtc($commit)
    $seenTicks=[long][Diagnostics.Stopwatch]::GetTimestamp()
    $seenTime=$seenTicks/[double]$frequency
    $since=($seenTicks-$firstTicks)/[double]$frequency
    if ($seenTime -ge $bound -or $seenTime -ge $inclusiveEnd) {throw 'Closed publication observation is late or unproven.'}
    Confirm-PublicationTimes $origin $data.finished_monotonic $elapsed $atSample ($micros/1000000.0) $since $bound $firstUtc.Ticks $utcExit.Ticks $sampleUtc.Ticks $birth.Ticks
    $proof=[ordered]@{registration_uuid=$claim.registration_uuid;claim_sha256=$regHash;owner_exit_sha256=$owner.hash;
        commit_name=$name;commit_identity=$id;commit_birth_utc_ticks=$birth.Ticks;origin_qpc_ticks=$firstTicks;
        observed_qpc_ticks=$seenTicks;qpc_frequency=$frequency;operating_cutoff=$bound;observed_elapsed_s=$since;inclusive_limit_s=8809}
    Write-New (Join-Path $batch 'publication_observation.json') $utf8.GetBytes(($proof | ConvertTo-Json -Compress)+[char]10)
    $removed=$false
    if ($null -ne $data.marker_identity) {
        # A late or uncertain result has no path here. Never delete a marker by its name.
        Test-Plain $marker
        if (Test-Marker $projectMarker) {throw 'A project-side marker appeared. Preserve both for inspection.'}
        $mh=[FirstE1Attempt3Kernel]::OpenMarker($marker)
        try {
            $mf=[IO.FileStream]::new($mh,[IO.FileAccess]::Read)
            try {
                if ([FirstE1Attempt3Kernel]::Id($mh) -cne $data.marker_identity -or (& $hex $sha.ComputeHash($mf)) -cne $regHash) {throw 'Marker identity or registration changed.'}
                [FirstE1Attempt3Kernel]::DeleteMarker($mh)
            } finally {$mf.Dispose()}
        } finally {$mh.Dispose()}
        if ([IO.File]::Exists($marker)) {throw 'Check the matching marker on the host.'}
        $removed=$true
    }
    $cleanup=[ordered]@{registration_uuid=$claim.registration_uuid;claim_sha256=$regHash;matched_marker_removed=$removed;marker_identity=$data.marker_identity}
    Write-New (Join-Path $batch 'owner_cleanup.json') $utf8.GetBytes(($cleanup | ConvertTo-Json -Compress)+[char]10)
    "First E1 recorded exit $code and the in-budget closed publication. The orchestrator can audit $batch."
    if($code -ne 0) {
        try {
            $advisory=Get-DiagnosticSummary $reader $code
            $registeredLabel=[FirstE1Attempt3Diagnostics]::Describe($advisory.check)
            Write-Output (Format-DiagnosticReport $advisory 'registered result' $registrationState $registeredLabel)
        } catch {Write-Output 'Original registered closure is authoritative; the separate preflight witness is unavailable.'}
    }
} catch {
    Seal-DiagnosticPipe $reader
    $ownerError=if ($_.Exception -is [IO.IOException]) {'io'} elseif ($_.Exception -is [UnauthorizedAccessException]) {'denied'} else {'refused'}
    $fault=[Math]::Min((& $clock),$end)
    if ($null -ne $firstFailure) {$fault=[Math]::Min($fault,$firstFailure)}
    try {Stop-AfterOwnerFault $fault}
    catch {Write-Warning 'Cleanup remains uncertain. Preserve all evidence.'}
    $actual=-1
    if ($null -ne $proc) {try {if($proc.HasExited){$actual=[int]$proc.ExitCode}} catch {}}
    $safe=Get-DiagnosticSummary $reader $actual
    try {$registrationState=Get-WitnessedRegistration} catch {$registrationState='partial_or_unverified'}
    $label=if ($null -eq $reader) {$safe.check} else {[FirstE1Attempt3Diagnostics]::Describe($safe.check)}
    $stageLabel=if ($ownerCause -ceq 'unobserved') {$ownerStage} else {$ownerStage+' ('+$ownerCause+')'}
    $message=Format-DiagnosticReport $safe $stageLabel $registrationState $label
    Write-Output $message
    if ($ticketMade) {
        try {
            $diagnostic=[ordered]@{attempt='first-e1-run6-attempt3';role='owner-diagnosis-only';owner_sha256=$ownerHash;host_sha256=$hostPin;script_sha256=$scriptPin;owner_stage=$ownerStage;owner_cause=$ownerCause;supervisor=$safe;check_label=$label;registration_observation=$registrationState}
            $diagnosticCut=[Math]::Min($inclusiveEnd,$fault+250)
            Publish-Control $diagnosisPath $utf8.GetBytes(($diagnostic | ConvertTo-Json -Depth 5 -Compress)+[char]10) $diagnosticCut
            Write-Output ('Diagnostic evidence: '+$diagnosisPath)
        } catch {Write-Output 'The separate diagnostic record could not be published within the original cutoff.'}
    }
    Write-Output ('UNCERTAIN: Preserve the marker, registration and diagnostic ticket. Do not repeat the paste. Owner condition: '+$ownerError+'.')
    throw ('First E1 attempt3 owner stopped. '+$message)
} finally {
    Seal-DiagnosticPipe $reader
    if ($null -ne $claim -and $null -ne $batch) {
        foreach ($entryName in @('owner_worker','generation_1','generation_2','generation_3')) {
            try {
                if ([IO.File]::Exists((Join-Path $batch ($entryName+'.json')))) {
                    $r=(Event-Record $entryName).data
                    $image=if ($entryName -ceq 'owner_worker') {'python.exe'} else {'AspenHysys.exe'}
                    [FirstE1Attempt3Kernel]::CloseRegistered([long]$r.owner_handle,[uint32]$r.pid,[long]$r.started,$image)
                }
            } catch {Write-Warning 'An unverified duplicate handle was left untouched.'}
        }
    }
    if ($proc) {$proc.Dispose()}
    foreach ($entry in $held) {$entry.Dispose()}
    $sha.Dispose()
}
"""  # END FIRST E1 OWNER ROUTINE

DIAGNOSTIC_CSHARP = OWNER_POWERSHELL.split("// BEGIN E1A3 DIAGNOSTICS\n", 1)[1].split(
    "\n// END E1A3 DIAGNOSTICS", 1
)[0]


OWNER_PASTE = r'''param([long]$first=0,[datetime]$utc=[datetime]::MinValue)
if ($first -le 0 -or $utc -eq [datetime]::MinValue) {return}
if ($first -gt [Diagnostics.Stopwatch]::GetTimestamp() -or $utc.Kind -ne [DateTimeKind]::Utc) {throw 'Invalid original owner clock.'}
& {
    $ErrorActionPreference='Stop'
    $source='@HOST@'
    $held=$null
    $sha=[Security.Cryptography.SHA256]::Create()
    try {
        $held=[IO.File]::OpenRead($source)
        $digest=[BitConverter]::ToString($sha.ComputeHash($held)).Replace('-','').ToLowerInvariant()
        if ($digest -cne '@HOST_SHA@') {throw 'First E1 host source differs.'}
        $held.Position=0
        $text=[IO.StreamReader]::new($held).ReadToEnd()
        $m=[regex]::Matches($text,'(?ms)^OWNER_POWERSHELL = r"""\r?\n(.*?)^"""  # END FIRST E1 OWNER ROUTINE\r?$')
        if ($m.Count -ne 1) {throw 'Missing or duplicate signed first-E1 owner routine.'}
        $body=$m[0].Groups[1].Value.Replace([string][char]13,'')
        $hash=[BitConverter]::ToString($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes($body))).Replace('-','').ToLowerInvariant()
        if ($hash -cne '@BODY_SHA@') {throw 'First E1 personal host routine differs.'}
        & ([ScriptBlock]::Create($body)) $first $utc '@HOST_SHA@' '@SCRIPT_SHA@'
    } finally {
        if ($held) {$held.Dispose()}
        $sha.Dispose()
    }
}
'''


OWNER_COMMAND = r"""& { $first=[long][Diagnostics.Stopwatch]::GetTimestamp(); $utc=[datetime]::UtcNow; $ErrorActionPreference='Stop'; $f=[IO.File]::OpenRead('C:\work\Sketch2Simulation_FYR_fork\logs\codex_notes\x59_first_e1_attempt3_owner.txt'); try { $s=[Security.Cryptography.SHA256]::Create(); try { $pin=[BitConverter]::ToString($s.ComputeHash($f)).Replace('-','').ToLowerInvariant(); if ($pin -cne '@PASTE_SHA@') {throw 'First E1 attempt 3 payload SHA-256 differs.'}; $f.Position=0; $decoder=[IO.StreamReader]::new($f,[Text.UTF8Encoding]::new($false,$true),$false,1024,$true); try { $body=$decoder.ReadToEnd() } finally { $decoder.Dispose() }; & ([ScriptBlock]::Create($body)) $first $utc } finally { $s.Dispose() } } finally { $f.Dispose() } }
"""


def render_paste(script_pin, host_pin):
    require(
        hexpin(script_pin) and hexpin(host_pin), "Expected both final SHA-256 values"
    )
    body = sha(OWNER_POWERSHELL.removeprefix("\n").encode("utf-8"))
    paste = OWNER_PASTE
    for field, value in {
        "HOST": str(HOST),
        "HOST_SHA": host_pin,
        "SCRIPT_SHA": script_pin,
        "BODY_SHA": body,
    }.items():
        paste = paste.replace("@" + field + "@", value)
    paste_pin = sha(paste.encode("utf-8"))
    command = OWNER_COMMAND.replace("@PASTE_SHA@", paste_pin)
    return {
        "script_sha256": script_pin,
        "host_sha256": host_pin,
        "body_sha256": body,
        "paste": paste,
        "paste_sha256": paste_pin,
        "command": command,
        "command_sha256": sha(command.encode("utf-8")),
        "approved_limit_s": TOTAL,
    }


def owner_material(script_pin, host_pin):
    """Render the one owner command after the complete release has been pinned."""
    release(script_pin, host_pin)
    return render_paste(script_pin, host_pin)


def observed_publication(
    claim,
    finish,
    owner,
    observation,
    *,
    finish_hash,
    owner_hash,
    name,
    identity,
    birth_ticks,
):
    uid = claim["registration_uuid"]
    origin = claim["started_monotonic"]
    cid = claim_record(claim)
    cut = finish["cutoff"]
    code = finish["result"]["exit_code"]
    require(finite(cut) and origin < cut <= origin + TOTAL, "Invalid operating cutoff")
    require(
        all(
            data.get("registration_uuid") == uid and data.get("claim_sha256") == cid
            for data in (finish, owner, observation)
        ),
        "Publication belongs to another registration",
    )
    require(
        owner.get("host_finish_sha256") == finish_hash
        and observation.get("owner_exit_sha256") == owner_hash
        and owner.get("actual_supervisor_exit") == code
        and type(owner.get("actual_supervisor_exit")) is int
        and type(owner.get("actual_worker_exit")) is int
        and owner["actual_worker_exit"] == finish["observed_worker_exit"]
        and type(owner.get("ended_generations")) is int
        and 0 <= owner["ended_generations"] <= 3
        and (owner["ended_generations"] == finish["generations"])
        and owner.get("started_monotonic") == origin
        and observation.get("commit_name") == name
        and observation.get("commit_identity") == identity
        and type(observation.get("commit_birth_utc_ticks")) is int
        and observation.get("commit_birth_utc_ticks") == birth_ticks
        and all(
            r.get("operating_cutoff") == cut and r.get("inclusive_limit_s") == TOTAL
            for r in (owner, observation)
        ),
        "Content, owner exit or closed token differs",
    )
    token = re.fullmatch(r"owner_commit_([0-9]+)_([a-f0-9]{64})\.receipt", name)
    require(
        token and token[2] == owner_hash,
        "Owner token does not publish these exact bytes",
    )
    issued = int(token[1]) / 1_000_000
    first, seen, freq = (
        observation[k]
        for k in ("origin_qpc_ticks", "observed_qpc_ticks", "qpc_frequency")
    )
    require(
        all(type(c) is int and 0 <= c < 2**63 for c in (first, seen, freq))
        and freq > 0
        and first / freq == origin,
        "Owner monotonic origin differs",
    )
    when = (seen - first) / freq
    exit_s, sample_s = (owner[k] for k in ("exit_elapsed_s", "sample_elapsed_s"))
    require(
        all(
            finite(x)
            for x in (exit_s, sample_s, when, observation["observed_elapsed_s"])
        )
        and 0
        <= finish["finished_monotonic"] - origin
        <= exit_s
        <= sample_s
        <= issued
        <= when
        and seen / freq < cut
        and math.isclose(
            when, observation["observed_elapsed_s"], abs_tol=2e-8, rel_tol=0
        ),
        "Late, contradictory or incomplete owner observation",
    )
    anchors = (
        (0, owner["origin_utc_ticks"]),
        (exit_s, owner["exit_utc_ticks"]),
        (sample_s, owner["sample_utc_ticks"]),
    )
    require(
        all(
            type(t) is int and t > 0 and abs((t - anchors[0][1]) / 1e7 - s) < 1
            for s, t in anchors
        )
        and anchors[0][1] <= anchors[1][1] <= anchors[2][1],
        "Owner UTC and monotonic observations disagree",
    )
    mapped = [s + (birth_ticks - utc) / 1e7 for s, utc in anchors]
    require(
        max(mapped) - min(mapped) < 1
        and max(mapped) + 1 < cut - origin
        and all(abs(x - when) < 1 for x in mapped),
        "NTFS birth cannot establish timely closed publication",
    )
    return when


def historical_phases(batch, claim, guard):
    last = claim["started_monotonic"]
    cutoff = end_for("preflight", last, last)
    registered = {}
    previous_transfer = last
    for index, name in enumerate(STAGES):
        filename = batch / ("phase_" + name + ".json")
        require(
            not path(str(filename) + ".pending").exists(), "Unfinished stage transfer"
        )
        if not path(filename).exists():
            continue
        require(len(registered) == index, "Missing an intermediate host phase")
        r = phase_record(batch, name, claim, guard)
        require(
            finite(r.get("transferred"))
            and last <= r["started"] <= r["transferred"] < cutoff
            and previous_transfer <= r["transferred"] < r["end"]
            and (name != "preflight" or r["started"] == claim["started_monotonic"]),
            "Historical stage order or cutoff differs",
        )
        registered[name] = r
        previous_transfer = r["transferred"]
        last, cutoff = r["started"], r["end"]
    return registered


def replay_worker_handoffs(batch, claim, guard, phases, finish):
    """Replay the same registered identities, observations, and time bounds as the host."""

    def reached(name):
        source = batch / (name + ".json")
        require(
            not path(str(source) + ".pending").exists(),
            "Unfinished host handoff: " + name,
        )
        return (
            checked_event(batch, name, claim, guard) if path(source).exists() else None
        )

    admitted = checked_event(batch, "owner_admitted", claim, guard)
    worker = checked_event(batch, "owner_worker", claim, guard)
    require(
        admitted.get("owner_pid") == claim["owner_pid"]
        and admitted.get("supervisor_pid") == claim["supervisor_pid"]
        and worker.get("image") == "python.exe"
        and all(
            type(worker.get(k)) is int and worker[k] > 0
            for k in ("pid", "started", "owner_handle")
        ),
        "Private owner admission or retained worker identity differs",
    )
    origin = claim["started_monotonic"]
    ordinary = finish["mode"] == "ordinary"
    finished = finish.get("finished_monotonic")
    require(
        finite(finished) and origin <= finished < finish["cutoff"],
        "Host finish outside its closing interval",
    )
    require(
        not path(batch / "job_fault.json.pending").exists(),
        "Unfinished private job fault",
    )
    fault_record = path(batch / "job_fault.json").exists()
    fault = None
    if fault_record:
        require(
            "live" in phases and not ordinary,
            "Worker job fault contradicts ordinary closure",
        )
        live = phases["live"]
        fault = read_job_fault(
            batch,
            claim,
            worker["pid"],
            live["started"],
            live["end"],
            worker_ended=True,
            guard=guard,
            observation_limit=finished,
        )
        require(
            fault is not None
            and finite(finish.get("earliest_failure"))
            and finish["earliest_failure"] <= fault.cutoff,
            "Worker failure deadline was extended",
        )
    ready, hist, qualified, go, ret = (
        reached(n)
        for n in (
            "worker_ready",
            "historical",
            "qualified",
            "activation_go",
            "live_return",
        )
    )
    if "live" in phases and not ordinary and ret is None and not fault_record:
        live = phases["live"]
        require(
            finite(finish.get("earliest_failure"))
            and finish["earliest_failure"] <= live["started"],
            "Unobserved worker disposition extended the live clock",
        )
    if "historical" in phases or ready is not None:
        require(
            ready is not None
            and ready.get("pid") == worker["pid"]
            and ready.get("parent") == claim["supervisor_pid"]
            and finite(ready.get("observed"))
            and origin <= ready["observed"] < phases["preflight"]["end"]
            and (
                "historical" not in phases
                or ready["observed"] <= phases["historical"]["started"]
            ),
            "Private worker readiness, parent or preflight time differs",
        )
    if "qualify" in phases or hist is not None:
        require(
            hist is not None
            and "historical" in phases
            and type(hist.get("auditor_pid")) is int
            and hist["auditor_pid"] > 0
            and hist.get("actual_exit") == 0
            and hist.get("r6_host_sha256") == R6_SHA
            and hexpin(hist.get("stdout_sha256"))
            and guard.hold(
                batch / "historical_stdout.txt", digest=hist["stdout_sha256"]
            )
            and same(
                validated_audit(hist["result"]),
                strict((batch / "historical_stdout.txt").read_bytes()),
            )
            and finite(hist.get("observed_monotonic"))
            and phases["historical"]["started"]
            <= hist["observed_monotonic"]
            < phases["historical"]["end"]
            and (
                "qualify" not in phases
                or hist["observed_monotonic"] <= phases["qualify"]["started"]
            ),
            "Historical audit, observed exit, bytes or handoff time differs",
        )
    if "arm" in phases or qualified is not None:
        require(
            qualified is not None
            and hist is not None
            and "qualify" in phases
            and qualified.get("pid") == worker["pid"]
            and qualified.get("historical_sha256") == sha(canonical(hist["result"]))
            and finite(qualified.get("observed"))
            and phases["qualify"]["started"]
            <= qualified["observed"]
            < phases["qualify"]["end"]
            and (
                "arm" not in phases or qualified["observed"] <= phases["arm"]["started"]
            ),
            "Private worker qualification, signed input or time differs",
        )
    if ordinary or go is not None:
        require(
            go is not None
            and qualified is not None
            and "live" in phases
            and type(go.get("marker_id")) is str
            and re.fullmatch(r"[0-9a-f]{16}:[0-9a-f]{32}", go["marker_id"])
            and go["marker_id"] == finish["marker_identity"]
            and type(go.get("worker_pid")) is int
            and go["worker_pid"] == worker["pid"]
            and io().clear_census(go["host_before"])
            and finite(go.get("observed"))
            and phases["live"]["started"] <= go["observed"] < phases["arm"]["end"],
            "Native release, worker identity, marker or fresh host census differs",
        )
    if ordinary or "closeout" in phases or ret is not None:
        require(
            ret is not None
            and go is not None
            and type(ret.get("pid")) is int
            and ret["pid"] == worker["pid"]
            and finite(ret.get("returned"))
            and go["observed"] <= ret["returned"] < phases["live"]["end"]
            and ret["returned"] <= finished
            and result_code(ret["result"]) is not None
            and (
                "closeout" not in phases
                or ret["returned"] == phases["closeout"]["started"]
            ),
            "Actual private worker return or transfer to closeout differs",
        )
    if ordinary:
        require(
            set(phases) == set(STAGES)
            and finish["worker_return"] == ret["returned"]
            and same(finish["result"], ret["result"])
            and finish["observed_worker_exit"] == result_code(ret["result"])
            and phases["closeout"]["transferred"] <= finished
            and finish["cutoff"] == phases["closeout"]["end"]
            and reached("private_reaped") is None
            and reached("emergency") is None
            and reached("owner_stop") is None,
            "Ordinary science and private closure differ",
        )
    else:
        alarm = checked_event(batch, "emergency", claim, guard)
        reaped = checked_event(batch, "private_reaped", claim, guard)
        stop = reached("owner_stop")
        require(
            phases
            and finish.get("cause_stage") == next(reversed(phases))
            and finite(alarm.get("cutoff"))
            and finite(alarm.get("observed"))
            and origin
            <= alarm["cutoff"]
            <= min(alarm["observed"], phases[finish["cause_stage"]]["end"])
            and (
                finish["cause_stage"] != "live"
                or alarm["cutoff"] <= phases["live"]["started"]
                or (fault is not None and fault.observed <= alarm["observed"])
                or (ret is not None and ret["returned"] <= alarm["observed"])
            )
            and (
                finish["cause_stage"] != "closeout"
                or ret["returned"] <= alarm["observed"]
            )
            and (
                stop is None
                or finite(stop.get("cutoff"))
                and alarm["cutoff"] <= stop["cutoff"]
            )
            and finish.get("activated_handoff") is (go is not None)
            and finish["result"].get("exit_code") == (27 if go is not None else REFUSED)
            and finish["result"].get("disposition")
            == ("interrupted" if go is not None else "preflight_refused")
            and type(reaped.get("worker_exit")) is int
            and reaped["worker_exit"] == finish["observed_worker_exit"]
            and reaped.get("cutoff") == finish["cutoffs"][1]
            and finite(reaped.get("observed"))
            and alarm["observed"] <= reaped["observed"] < reaped["cutoff"]
            and reaped["observed"] <= finished,
            "Emergency did not establish the actual registered worker shutdown and first deadline",
        )
    return go is not None


def audit():
    """Read the immutable first-E1 publication and archived sources; never create a native process."""
    with contextlib.ExitStack() as stack:
        guard = io().HeldEvidence(stack)
        claim = read(CLAIM, guard)
        script_pin, host_pin = claim["script_sha256"], claim["host_sha256"]
        release(script_pin, host_pin)
        batch = verified_claim(claim, script_pin, host_pin)
        ticket_for_claim(claim, guard)
        require(
            all(
                same(read(p / "registration.json", guard), claim)
                for p in (batch, RESERVATION)
            ),
            "The permanent registrations differ",
        )
        require(
            not path(batch / "closeout_uncertain.json").exists(),
            "Host inspection remains",
        )
        prep = checked_event(batch, "preparation", claim, guard)
        require(
            same(prep["before_m2_manifest"], POST_ISSUE_MANIFEST_PIN),
            "Archived initial C0 differs",
        )
        guard.hold(
            RESERVATION / "before_m2_manifest.json",
            fingerprint=prep["before_m2_copy"],
            digest=POST_ISSUE_MANIFEST_PIN["sha256"],
        )
        expected_archive = {
            **RELEASE_FILES,
            "science.py": script_pin,
            "host.py": host_pin,
        }
        require(
            set(prep["archive"]) == set(expected_archive),
            "Archived release is incomplete",
        )
        for rel, pin in expected_archive.items():
            guard.hold(
                RESERVATION / "registered_sources" / rel,
                fingerprint=prep["archive"][rel],
                digest=pin,
            )
        phase = historical_phases(batch, claim, guard)
        finish = checked_event(batch, "host_finish", claim, guard)
        owner = read(batch / "owner_exit.json", guard)
        proof = read(batch / "publication_observation.json", guard)
        cleanup = read(batch / "owner_cleanup.json", guard)
        require(
            cleanup.get("registration_uuid") == claim["registration_uuid"]
            and cleanup.get("claim_sha256") == claim_record(claim)
            and same(cleanup.get("marker_identity"), finish.get("marker_identity"))
            and cleanup.get("matched_marker_removed")
            is (finish.get("marker_identity") is not None)
            and io().clear_census(finish["observed_host_after"]),
            "Host cleanup was not verified",
        )
        mode = finish["mode"]
        result = finish["result"]
        gated = replay_worker_handoffs(batch, claim, guard, phase, finish)
        identifiers = registered_generations(batch, claim, guard)
        worker = checked_event(batch, "owner_worker", claim, guard)
        ended = owner.get("ended_objects")
        require(
            owner.get("worker_pid") == worker["pid"]
            and owner.get("worker_started") == worker["started"]
            and type(ended) is list
            and len(ended) == len(identifiers)
            and all(
                type(rec) is dict
                and rec.get("sequence") == seq
                and (rec.get("pid"), rec.get("started")) == identity
                and type(rec.get("actual_exit")) is int
                and rec["actual_exit"] >= 0
                for seq, (rec, identity) in enumerate(zip(ended, identifiers), 1)
            ),
            "Owner did not observe termination of the same retained worker and Aspen generations",
        )
        require(
            finish.get("generations") == len(identifiers)
            and (not identifiers or gated)
            and same(
                session_evidence(
                    batch,
                    claim,
                    guard,
                    set(identifiers),
                    mode == "ordinary" and requires_scientific_start(result),
                ),
                finish["native_session"],
            ),
            "Closed native generation and G1 journal evidence differs",
        )
        if mode == "ordinary":
            verify_native_science(result, finish["native_session"])
            require(
                set(result["evidence_sha256"]) == set(finish["scientific_archive"]),
                "Terminal evidence roster differs",
            )
            for rel, pin in result["evidence_sha256"].items():
                src = ROOT / rel
                require(STUDY in path(src).parents, "Wrong scientific evidence path")
                guard.hold(
                    batch / "scientific_evidence" / src.relative_to(STUDY),
                    digest=pin,
                    fingerprint=finish["scientific_archive"][rel]["archive"],
                )
        elif mode == "emergency":
            e = checked_event(batch, "emergency", claim, guard)
            require(
                result["exit_code"] in (27, REFUSED)
                and result["purpose_met"] is False
                and finish["earliest_failure"] == e["cutoff"]
                and list(
                    emergency_bounds(
                        claim["started_monotonic"], e["cutoff"], e["observed"]
                    )
                )
                == finish["cutoffs"]
                and finish["cutoff"] == finish["cutoffs"][-1],
                "Wrong emergency receipt or extended tail",
            )
        else:
            raise HostError("Unknown host closure mode")
        files = list(batch.glob("owner_commit_*"))
        require(len(files) == 1, "Expected one final closed owner publication")
        token = path(files[0])
        st = token.stat()
        require(st.st_size == 0, "The final commit token must be empty")
        guard.hold(token)
        elapsed = observed_publication(
            claim,
            finish,
            owner,
            proof,
            finish_hash=guard.hold(batch / "host_finish.json")["sha256"],
            owner_hash=guard.hold(batch / "owner_exit.json")["sha256"],
            name=token.name,
            identity=f"{st.st_dev:016x}:{st.st_ino:032x}",
            birth_ticks=621355968000000000 + st.st_birthtime_ns // 100,
        )
        return {
            "verified": True,
            "profile": PROFILE,
            "registration_uuid": claim["registration_uuid"],
            "log_dir": str(batch),
            "observed_s": elapsed,
            "result": result,
        }


def main(argv):
    global trace
    if argv[:1] == ["--supervise"]:
        trace = PreflightTrace(sys.stderr.buffer)
        step("bootstrap")
    if argv == ["--audit"]:
        print(json.dumps(audit(), allow_nan=False), flush=True)
        return 0
    require(
        len(argv) == 4 and argv[0] in ("--private", "--supervise"),
        "Expected the reviewed personal owner procedure",
    )
    step("release")
    release(argv[1], argv[2])
    step("runtime")
    shared().verify_venv_runtime()
    step("clock")
    origin = float(argv[3])
    require(
        finite(origin) and 0 <= time.monotonic() - origin < STAGES["preflight"],
        "Invalid or late owner clock",
    )
    step("private.pipe")
    require(not sys.stdin.isatty(), "Private pipe from reviewed owner launch required")
    token = sys.stdin.buffer.readline(80).decode("ascii").strip()
    require(hexpin(token), "Missing private one-use handoff")
    if argv[0] == "--private":
        return worker(origin, argv[1], argv[2], token)
    return supervised(origin, argv[1], argv[2], token)


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except (HostError, OSError, ValueError, KeyError, TypeError) as exc:
        if trace is not None:
            trace.failed(exc)
        else:
            print("First E1 attempt3 view refused.", file=sys.stderr, flush=True)
        sys.exit(UNCERTAIN)
