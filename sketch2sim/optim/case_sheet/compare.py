"""The comparison of two contents of a JSON file, by the rules of ``roundtrip`` and
``compare``.

Numbers are compared by value (1 equals 1.0); a bool is not a number; an absent key is not
null; a text is compared exactly; the order of a mapping's keys and of a list's items is
compared too. A number whose type changed (a whole-valued float that came back as an int)
is not a difference: it is listed apart, by its place, never by its value.

Each place is a key path of the file. A key of the formats is named; a key that names a
component, a species or a constant is named by its position only.
"""

from __future__ import annotations

from typing import Any

from . import catalogue as cat
from .tables import Problem, is_number

__all__ = ["compare_content"]


def _child(where: str, key: Any, position: int, data: bool) -> str:
    if not data and isinstance(key, str) and key in cat.FORMAT_KEYS:
        return f"{where}.{key}" if where else key
    return f"{where}[{position}]"


def _walk(a: Any, b: Any, where: str, file: str, data: bool, out: list[Problem], kinds: list[Problem]) -> None:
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
                out.append(Problem("absent", file=file, where=_child(where, key, position, data)))
        for position, key in enumerate(b_keys):
            if key not in a:
                out.append(Problem("extra", file=file, where=_child(where, key, position, data)))
        if [k for k in a_keys if k in b] != [k for k in b_keys if k in a]:
            out.append(Problem("order", file=file, where=place))
        for position, key in enumerate(a_keys):
            if key in b:
                child = _child(where, key, position, data)
                _walk(a[key], b[key], child, file, key in cat.DATA_KEYED, out, kinds)
        return
    if isinstance(a, list):
        if len(a) != len(b):
            out.append(Problem("length", file=file, where=place))
        for i, (x, y) in enumerate(zip(a, b)):
            _walk(x, y, f"{where}[{i}]", file, False, out, kinds)
        return
    if a != b:
        out.append(Problem("differs", file=file, where=place))


def compare_content(original: Any, converted: Any, file: str) -> tuple[list[Problem], list[Problem]]:
    """The differences between two contents of one file, and the places where a number
    came back with another type (not a difference)."""
    out: list[Problem] = []
    kinds: list[Problem] = []
    _walk(original, converted, "", file, False, out, kinds)
    return out, kinds
