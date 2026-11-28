"""The one place that touches Aspen HYSYS through COM (plan section 5: ``HysysSession``).

- :mod:`.processes`: the AspenHysys.exe processes (PID, thread count and start time)
  and the start check of decision 16.
- :mod:`.session`: :class:`HysysSession`, one process and one open case.
- :mod:`.com_facts`: the registry of COM members verified on HYSYS V11
  (``hysys_com_facts.json``), which the validator imports and which is rendered into
  ``docs/optimization/HYSYS_COM_OPTIMIZATION_FACTS.md``.
"""

from .processes import (
    Census,
    Entry,
    ProcessTable,
    ProcessTableError,
    WindowsProcessTable,
    census,
)
from .session import (
    MAX_RESTARTS_WITHOUT_SOLVE,
    HysysSession,
    RestartLimit,
    SessionError,
    SessionTimeout,
    StartRefused,
)

__all__ = [
    "MAX_RESTARTS_WITHOUT_SOLVE",
    "Census",
    "Entry",
    "HysysSession",
    "ProcessTable",
    "ProcessTableError",
    "RestartLimit",
    "SessionError",
    "SessionTimeout",
    "StartRefused",
    "WindowsProcessTable",
    "census",
]
