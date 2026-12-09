"""Errors of the settings loader C0.

C0 lists every problem of one layer before it refuses a workbook: first every
cell problem (formulas, formats, text in number cells, merged or hidden rows,
unknown or duplicate keys), then, once every cell reads, every row, range, unit
and relation problem. Each problem names the cell (``sheet!B7``) or the
settings path (``run.purity_min``) it is about.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Problem:
    where: str
    message: str

    def __str__(self) -> str:
        return f"{self.where}: {self.message}"


class SettingsError(Exception):
    """The workbook (or a fill) is refused; nothing was written."""

    header = "C0 refused the settings workbook"

    def __init__(self, problems: list[Problem]):
        self.problems = list(problems)
        lines = "\n".join(f"  - {p}" for p in self.problems)
        super().__init__(f"{self.header} ({len(self.problems)} problem(s)):\n{lines}")


class FillError(SettingsError):
    """A C1.1 fill failed re-validation: the run stops at C1.1's stop."""

    header = "C0 refused the fills of the Knowledge Agent C1.1"


class BlankRequiredRows(Exception):
    """Required workbook rows are blank and no fill completes them.

    From M3 the Knowledge Agent C1.1 fills such rows with a source or stops
    the run with ``questions.json``; until then the user fills the rows.
    """

    def __init__(self, rows: list[str], cells: dict[str, str]):
        self.rows = list(rows)
        listed = "\n".join(f"  - {r} ({cells.get(r, 'no row')})" for r in self.rows)
        super().__init__(
            "Required workbook rows are blank. They go to the Knowledge Agent "
            "C1.1, which fills them with a source or stops the run (built at "
            f"M3); until then, fill them in the workbook:\n{listed}"
        )
