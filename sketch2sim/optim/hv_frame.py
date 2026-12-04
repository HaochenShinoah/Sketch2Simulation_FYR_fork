"""The paper's fixed hypervolume frame, one per case (sprint stream A-S2, step 7).

The engine's own reference point and ideal-nadir frame (``engine/reference.py``)
depend on the rows of each search, so they cannot compare arms or seeds. The
paper uses one fixed frame per case instead, made once from the base row's
metrics before any search arm or seed and written to ``hv_frame.json`` with its
SHA-256; every arm and seed reads that same file. The engine's frame is left as
it is.

Rule, on each objective c of ``capex_MUSD``, ``opex_MUSD_y``, ``co2e_kg_t`` (all
minimised): z_c = (f_c - f_base,c) / |f_base,c|, and the reference point is
z = +margin on every axis. A base value of zero, or one that is missing or not
finite, cannot scale its axis: the frame is refused (stop and ask Haochen). The
margin 0.5 is proposed; Haochen confirms it before A-S1's milestone 4.
"""

from __future__ import annotations

import hashlib
import json
import math
import numbers
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

from sketch2sim.optim.engine.hypervolume import hypervolume

__all__ = [
    "DEFAULT_MARGIN",
    "FORMAT",
    "OBJECTIVES",
    "RULE",
    "FrameError",
    "fixed_frame",
    "frame_sha256",
    "hypervolume_curve",
    "normalise",
    "read_frame",
    "write_frame",
]

OBJECTIVES: tuple[str, str, str] = ("capex_MUSD", "opex_MUSD_y", "co2e_kg_t")
RULE = "z = (f - f_base) / |f_base|; reference z = +margin"
DEFAULT_MARGIN = 0.5
"""Proposed in brief A-S2; an open question to Haochen (progress note A-S2)."""
FORMAT = "s2s-hv-frame-1"


class FrameError(ValueError):
    """A frame that cannot be built or used: refused, never patched."""


def _number(value: Any, what: str) -> float:
    if isinstance(value, bool) or not isinstance(value, numbers.Real):
        raise FrameError(f"{what} must be a real number, got {value!r}")
    number = float(value)
    if not math.isfinite(number):
        raise FrameError(f"{what} must be finite, got {value!r}")
    return number


def fixed_frame(
    base_metrics: Mapping[str, float], *, margin: float = DEFAULT_MARGIN
) -> dict[str, Any]:
    """The fixed frame from the base row's metrics (``row["metrics"]`` of E1).

    A zero, missing or non-finite base objective is refused: stop and ask
    Haochen (brief A-S2, section 10).
    """
    if not isinstance(base_metrics, Mapping):
        raise FrameError("base_metrics must be the base row's metrics mapping")
    margin = _number(margin, "margin")
    if margin <= 0:
        raise FrameError(f"margin must be above 0, got {margin!r}")
    base = {}
    for name in OBJECTIVES:
        if base_metrics.get(name) is None:
            raise FrameError(
                f"the base row has no {name}: the frame cannot be built (ask Haochen)"
            )
        value = _number(base_metrics[name], f"base {name}")
        if value == 0:
            raise FrameError(
                f"the base {name} is 0 and cannot scale its axis (ask Haochen)"
            )
        base[name] = value
    return {
        "objectives": list(OBJECTIVES),
        "base": base,
        "scale": {name: abs(value) for name, value in base.items()},
        "reference": {name: margin for name in OBJECTIVES},
        "margin": margin,
        "rule": RULE,
    }


def _checked(frame: Mapping[str, Any]) -> Mapping[str, Any]:
    if not isinstance(frame, Mapping) or list(frame.get("objectives", ())) != list(
        OBJECTIVES
    ):
        raise FrameError(f"a frame over {list(OBJECTIVES)} is required")
    if frame.get("rule") != RULE:
        raise FrameError(f"the frame's rule is not {RULE!r}")
    for part in ("base", "scale", "reference"):
        values = frame.get(part)
        if not isinstance(values, Mapping) or set(values) != set(OBJECTIVES):
            raise FrameError(f"frame.{part} must name exactly {list(OBJECTIVES)}")
    for name in OBJECTIVES:
        base = _number(frame["base"][name], f"frame.base.{name}")
        scale = _number(frame["scale"][name], f"frame.scale.{name}")
        if base == 0 or scale != abs(base):
            raise FrameError(f"frame.scale.{name} must be |frame.base.{name}| above 0")
        reference = _number(frame["reference"][name], f"frame.reference.{name}")
        if reference != _number(frame.get("margin"), "frame.margin"):
            raise FrameError("every reference coordinate equals the margin")
    return frame


def normalise(
    row_metrics: Mapping[str, float], frame: Mapping[str, Any]
) -> tuple[float, float, float]:
    """The row's point in the frame: z_c = (f_c - f_base,c) / |f_base,c|."""
    frame = _checked(frame)
    if not isinstance(row_metrics, Mapping):
        raise FrameError("row_metrics must be a row's metrics mapping")
    point = []
    for name in OBJECTIVES:
        if row_metrics.get(name) is None:
            raise FrameError(f"the row has no {name}")
        value = _number(row_metrics[name], name)
        point.append((value - frame["base"][name]) / frame["scale"][name])
    return tuple(point)  # type: ignore[return-value]


def _feasible_row(row: Mapping[str, Any]) -> bool:
    """Stage 1 ``ok`` and every slack at or above 0 (E1's ``is_feasible``)."""
    from sketch2sim.optim.evaluator import is_feasible

    return is_feasible(row)


def hypervolume_curve(
    rows: Sequence[Mapping[str, Any]],
    frame: Mapping[str, Any],
    *,
    feasible: Callable[[Mapping[str, Any]], bool] | None = None,
) -> list[tuple[int, float]]:
    """(evaluation index, hypervolume of the feasible converged rows so far).

    ``rows`` are E1 ledger rows of one search in evaluation order; the index is
    the 1-based position in ``rows``. A row counts when ``feasible(row)`` holds
    (default: E1's ``is_feasible``, stage 1 ok and every slack at or above 0);
    its point is :func:`normalise` of ``row["metrics"]`` against the frame's
    reference z = +margin, through ``engine.hypervolume.hypervolume``. A
    feasible row without an objective is refused by name.
    """
    frame = _checked(frame)
    test = _feasible_row if feasible is None else feasible
    reference = [frame["reference"][name] for name in OBJECTIVES]
    points: list[tuple[float, float, float]] = []
    curve = []
    for index, row in enumerate(rows, start=1):
        if test(row):
            metrics = row.get("metrics") if isinstance(row, Mapping) else None
            try:
                points.append(normalise(metrics, frame))
            except FrameError as error:
                raise FrameError(f"feasible row {index}: {error}") from error
        curve.append((index, hypervolume(points, reference) if points else 0.0))
    return curve


def _canonical(frame: Mapping[str, Any]) -> str:
    return json.dumps(
        frame, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    )


def frame_sha256(frame: Mapping[str, Any]) -> str:
    """SHA-256 of the frame's canonical JSON (sorted keys, no spaces)."""
    return hashlib.sha256(_canonical(_checked(frame)).encode("utf-8")).hexdigest()


def write_frame(path: str | Path, frame: Mapping[str, Any]) -> str:
    """Write ``hv_frame.json`` (format, frame, sha256) and return the frame's SHA-256.

    An existing file is never overwritten: one frame per case, made once.
    """
    target = Path(path)
    digest = frame_sha256(frame)
    text = json.dumps(
        {"format": FORMAT, "frame": dict(frame), "sha256": digest},
        indent=2,
        sort_keys=True,
        ensure_ascii=False,
        allow_nan=False,
    )
    try:
        with target.open("x", encoding="utf-8") as handle:
            handle.write(text + "\n")
    except FileExistsError as error:
        raise FrameError(f"{target} exists: a case keeps its first frame") from error
    return digest


def read_frame(path: str | Path) -> tuple[dict[str, Any], str]:
    """Read ``hv_frame.json``; refuse a file whose frame does not match its hash."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, Mapping) or data.get("format") != FORMAT:
        raise FrameError(f"{path} is not a {FORMAT} file")
    frame = data.get("frame")
    digest = frame_sha256(frame)
    if digest != data.get("sha256"):
        raise FrameError(f"{path}: the frame does not match its sha256")
    return dict(frame), digest
