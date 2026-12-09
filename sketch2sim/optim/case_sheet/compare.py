from __future__ import annotations

from typing import Any

from . import catalogue as cat
from .convert import REACTIONS
from .tables import Problem, is_number

__all__ = ["compare_content"]


def _child(where: str, key: Any, position: int, data: bool, names: frozenset[str]) -> str:
    if not data and isinstance(key, str) and key in names:
        return f"{where}.{key}" if where else key
    return f"{where}[{position}]"


def _absence(file: str, where: str, key: Any, value: Any) -> bool:
    """The one absence that is listed apart: a reactions file without ``limits``, against
    an empty list of limits on the other side."""
    return file == REACTIONS and where == "" and key == "limits" and isinstance(value, list) and not value


def _walk(a: Any, b: Any, where: str, file: str, data: bool, out: list[Problem], kinds: list[Problem],
          names: frozenset[str]) -> None:
    place = where or "file"
    if is_number(a) and is_number(b):
        if a != b:
            out.append(Problem("differs", file=file, where=place))
        elif type(a) is not type(b):
            kinds.append(Problem("number_type", file=file, where=place))
        return
    if type(a) is not type(b):
        out.append(Problem("type", file=file, where=place))
        return
    if isinstance(a, dict):
        a_keys = list(a)
        b_keys = list(b)
        for position, key in enumerate(a_keys):
            if key not in b:
                code, into = ("absent_key", kinds) if _absence(file, where, key, a[key]) else ("absent", out)
                into.append(Problem(code, file=file, where=_child(where, key, position, data, names)))
        for position, key in enumerate(b_keys):
            if key not in a:
                code, into = ("absent_key", kinds) if _absence(file, where, key, b[key]) else ("extra", out)
                into.append(Problem(code, file=file, where=_child(where, key, position, data, names)))
        if [k for k in a_keys if k in b] != [k for k in b_keys if k in a]:
            kinds.append(Problem("key_order", file=file, where=place))
        for position, key in enumerate(a_keys):
            if key in b:
                child = _child(where, key, position, data, names)
                _walk(a[key], b[key], child, file, key in cat.DATA_KEYED, out, kinds, names)
        return
    if isinstance(a, list):
        if len(a) != len(b):
            out.append(Problem("length", file=file, where=place))
        for i, (x, y) in enumerate(zip(a, b)):
            _walk(x, y, f"{where}[{i}]", file, False, out, kinds, names)
        return
    if a != b:
        out.append(Problem("differs", file=file, where=place))


def compare_content(original: Any, converted: Any, file: str,
                    names: frozenset[str] = cat.FORMAT_KEYS) -> tuple[list[Problem], list[Problem]]:
    """The differences between two contents of one file, and the places listed apart: a
    number that came back with another type, an object whose keys stand in another order,
    a reactions file's missing ``limits`` against an empty list. ``names`` are the key names
    that a place names (the case workbook's formats by default; ``SOURCE_FORMAT_KEYS`` for
    the source file and the drawing record); any other key is named by its position."""
    out: list[Problem] = []
    kinds: list[Problem] = []
    _walk(original, converted, "", file, False, out, kinds, names)
    return out, kinds
