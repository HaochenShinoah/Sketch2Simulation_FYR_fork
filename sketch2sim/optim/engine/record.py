"""The files E3 writes into a search folder: ``search.json``, ``optimizer_config.json`` and
``screening.json`` (schemas sections 5 and 12; points 4 and 6 of
``orch_decisions_m_optimizer.md``, 2026-11-28, auto mode, for Haochen's confirmation).

E3 writes each file atomically (a temporary file beside it, flushed and fsynced, then
``os.replace``). ``search.json`` gets each part when it arises: the search id and the seed
when E3 first enters the search, E4's two fields after phase 0, the reference point and
the frame with their rules when phase 1 ends, the stop rule at the end (ε and ε_g are
F1's, M4). ``screening.json`` is a code-side file of the search folder (point 6), the one
place to move when plan 9.4 item (7) is settled at M4. E1's ledger is never written here.
"""

from __future__ import annotations

import json
import os
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from sketch2sim.optim.evaluator import LEDGER_NAME, Ledger

__all__ = [
    "CONFIG_JSON",
    "SCREENING_JSON",
    "SEARCH_JSON",
    "RecordError",
    "SearchRecord",
    "read_json",
    "write_json_atomic",
]

SEARCH_JSON = "search.json"
CONFIG_JSON = "optimizer_config.json"
SCREENING_JSON = "screening.json"
"""The names of E3's files in the search folder (schemas section 12; point 6)."""


class RecordError(ValueError):
    """A search folder or a stored file E3 cannot use."""


def write_json_atomic(path: str | os.PathLike[str], data: Any) -> None:
    """Write ``data`` as JSON to ``path`` atomically."""
    target = Path(path)
    temporary = target.with_name(target.name + ".tmp")
    text = json.dumps(
        data, indent=1, ensure_ascii=True, allow_nan=False, sort_keys=False
    )
    with open(temporary, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text + "\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, target)


def read_json(path: str | os.PathLike[str]) -> Any | None:
    """A stored JSON file, or None when it does not exist."""
    target = Path(path)
    if not target.exists():
        return None
    try:
        return json.loads(target.read_text(encoding="utf-8"), parse_constant=_refuse)
    except (OSError, ValueError) as error:
        raise RecordError(f"{target} is not readable JSON: {error}") from None


def _refuse(name: str) -> Any:
    raise ValueError(f"{name} is not a JSON number")


class SearchRecord:
    """``search.json`` of one search folder, read at open and written on each change;
    with no folder it is kept in memory only (a test)."""

    def __init__(self, folder: str | os.PathLike[str] | None) -> None:
        if folder is not None and not str(folder).strip():
            raise RecordError("the search folder's name is blank")
        self.folder = None if folder is None else Path(folder)
        if self.folder is not None and not self.folder.is_dir():
            raise RecordError(f"{self.folder} is not a folder: the caller makes it")
        path = None if self.folder is None else self.folder / SEARCH_JSON
        stored = None if path is None else read_json(path)
        if path is not None and path.exists() and not isinstance(stored, dict):
            raise RecordError(f"{SEARCH_JSON} does not hold one JSON object")
        self.data: dict[str, Any] = dict(stored or {})
        self.memory_config: dict[str, Any] | None = None

    def get(self, key: str, default: Any = None) -> Any:
        return self.data.get(key, default)

    def set(self, key: str, value: Any) -> None:
        """Set one part and write the file; a refused value changes nothing."""
        self.update({key: value})

    def update(self, fields: Mapping[str, Any]) -> None:
        """Persist related fields together before exposing them to this process."""
        data = {**self.data, **fields}
        json.dumps(data, allow_nan=False)
        self._write(SEARCH_JSON, data)
        self.data = data

    def has_ledger_data(self) -> bool:
        """Earlier E1 bytes can also survive an interruption before E4 or a stop."""
        if self.folder is None:
            return False
        path = self.folder / LEDGER_NAME
        return path.is_file() and path.stat().st_size > 0

    def producing_rows(
        self, base_case_id: str, initial: Mapping[str, float]
    ) -> list[dict]:
        """Read the established ledger's base attribution without touching either E1 port."""
        if self.folder is None:
            raise RecordError(
                "an established search needs its durable E1 ledger to verify the producing base"
            )
        ledger = Ledger(self.folder)
        if not ledger.rows:
            raise RecordError("the established search has no durable E1 base row")
        with ledger.path.open("rb") as stream:
            stream.seek(-1, os.SEEK_END)
            if stream.read(1) != b"\n":
                raise RecordError(
                    "the established search ledger has an incomplete final line"
                )
        ids = [row["eval_id"] for row in ledger.rows]
        bases = [row for row in ledger.rows if row.get("origin") == "base"]
        if (
            len(bases) != 1
            or bases[0] is not ledger.rows[0]
            or bases[0].get("x") != initial
            or {row.get("base_case_id") for row in ledger.rows} != {base_case_id}
            or ids != list(range(1, len(ids) + 1))
        ):
            raise RecordError(
                "the search ledger does not prove a unique matching producing base"
            )
        return ledger.rows

    def write_config(self, config: Mapping[str, Any]) -> None:
        self._write(CONFIG_JSON, dict(config))
        if self.folder is None:
            self.memory_config = dict(config)

    def screening_matches(self, screening: Mapping[str, Any]) -> bool | None:
        """Compare measured effects with either historical rendering, or None if new."""
        if self.folder is None or not (self.folder / SCREENING_JSON).exists():
            return None
        old = read_json(self.folder / SCREENING_JSON)
        if old == screening:
            return True
        if "variables" not in screening:
            return False
        legacy = {
            **screening,
            "variables": {
                name: {
                    k: v for k, v in entry.items() if k != "effects_survived_by_metric"
                }
                for name, entry in screening["variables"].items()
            },
        }
        return old == legacy

    def write_screening(self, screening: Mapping[str, Any]) -> None:
        if not self.screening_matches(screening):
            self._write(SCREENING_JSON, dict(screening))

    def _write(self, name: str, data: Any) -> None:
        if self.folder is not None:
            write_json_atomic(self.folder / name, data)
