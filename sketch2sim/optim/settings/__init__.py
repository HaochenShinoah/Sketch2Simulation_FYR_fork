"""The settings workbook and its deterministic loader C0 (decision 13).

Every number a user may set lives in one workbook, ``optim_settings.xlsx``;
the template ships here (:data:`TEMPLATE_PATH`) and is copied per project.
C0 reads it once per run, refuses anything that could be read wrongly,
validates it with a pydantic model, hands blank required rows to the
Knowledge Agent C1.1, and freezes ``settings_resolved.json`` in the run folder
``runs/<run_name>/`` before HYSYS starts.

Command line: ``python -m sketch2sim.optim.settings --help``.
"""

from __future__ import annotations

from sketch2sim.optim.run_folder import RunFolder, RunFolderError
from sketch2sim.optim.settings.catalogue import LOADER_VERSION
from sketch2sim.optim.settings.errors import (
    BlankRequiredRows,
    FillError,
    Problem,
    SettingsError,
)
from sketch2sim.optim.settings.loader import (
    SEARCH_IDENTITY_EXCLUDED,
    TEMPLATE_PATH,
    Change,
    ChangeReport,
    Fill,
    FrozenSettings,
    LoadedSettings,
    apply_fills,
    change_report,
    compare_settings,
    freeze_settings,
    in_search_identity,
    load_settings,
    run_c0,
    settings_identity_payload,
    settings_identity_sha256,
    settings_sha256,
)

__all__ = [
    "LOADER_VERSION",
    "SEARCH_IDENTITY_EXCLUDED",
    "TEMPLATE_PATH",
    "BlankRequiredRows",
    "Change",
    "ChangeReport",
    "Fill",
    "FillError",
    "FrozenSettings",
    "LoadedSettings",
    "Problem",
    "RunFolder",
    "RunFolderError",
    "SettingsError",
    "apply_fills",
    "change_report",
    "compare_settings",
    "freeze_settings",
    "in_search_identity",
    "load_settings",
    "run_c0",
    "settings_identity_payload",
    "settings_identity_sha256",
    "settings_sha256",
]
