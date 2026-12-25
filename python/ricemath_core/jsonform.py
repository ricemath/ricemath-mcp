"""Turn a Python result into plain JSON: no repr, a depth limit of 6, finite numbers only."""

from __future__ import annotations

import dataclasses
import enum
import math
from fractions import Fraction
from typing import Any

DEPTH_MAX = 6
NOTE = "a number that is not finite is given as the text nan, inf or -inf"


def to_json(value: Any, notes: list[str] | None = None) -> Any:
    """Return the plain JSON form of a value. A non-finite number adds NOTE to `notes`."""
    return _convert(value, 0, notes if notes is not None else [])


def with_note(value: Any) -> tuple[Any, str | None]:
    """Return (json value, note or None)."""
    notes: list[str] = []
    out = _convert(value, 0, notes)
    return out, (NOTE if notes else None)


def _public_attributes(obj: Any) -> dict[str, Any]:
    """Read the public, non-callable attributes of an object (slots, properties, fields)."""
    names: list[str] = []
    for klass in reversed(type(obj).__mro__):
        if klass is object:
            continue
        for name, attr in vars(klass).items():
            if name.startswith("_"):
                continue
            if isinstance(attr, (property, classmethod, staticmethod)) and not isinstance(attr, property):
                continue
            if callable(attr) and not isinstance(attr, property):
                continue
            if name not in names:
                names.append(name)
    for name in getattr(obj, "__dict__", {}):
        if not name.startswith("_") and name not in names:
            names.append(name)
    out: dict[str, Any] = {}
    for name in names:
        try:
            item = getattr(obj, name)
        except Exception:  # an attribute that cannot be read is left out
            continue
        if not callable(item):
            out[name] = item
    return out


def _convert(value: Any, depth: int, notes: list[str]) -> Any:
    """Convert one value; a value below the depth limit becomes a short text."""
    if value is None or isinstance(value, (bool, str)):
        return value
    if isinstance(value, enum.Enum):
        return value.name
    if isinstance(value, int):
        return int(value)
    if isinstance(value, float):
        if math.isfinite(value):
            return value
        notes.append(NOTE)
        return "nan" if math.isnan(value) else ("inf" if value > 0 else "-inf")
    if isinstance(value, Fraction):
        return f"{value.numerator}/{value.denominator}"
    if depth >= DEPTH_MAX:
        return "depth limit"
    if hasattr(value, "numerator") and hasattr(value, "denominator") and not isinstance(value, type):
        return f"{value.numerator}/{value.denominator}"
    if isinstance(value, tuple) and hasattr(value, "_fields"):
        return {k: _convert(getattr(value, k), depth + 1, notes) for k in value._fields}
    if isinstance(value, (list, tuple, set, frozenset)):
        return [_convert(v, depth + 1, notes) for v in value]
    if isinstance(value, (bytes, bytearray)):
        return [int(b) for b in value]
    if isinstance(value, dict):
        return {str(k): _convert(v, depth + 1, notes) for k, v in value.items()}
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return {f.name: _convert(getattr(value, f.name), depth + 1, notes) for f in dataclasses.fields(value)}
    attrs = _public_attributes(value)
    if attrs:
        return {k: _convert(v, depth + 1, notes) for k, v in attrs.items()}
    return {"type": type(value).__name__}
