"""Turn a Python result into plain JSON: no repr, a depth limit of 6, finite numbers only."""

from __future__ import annotations

import dataclasses
import enum
import math
from typing import Any

from .errors import ToolError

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


def _class_names(obj: Any) -> list[str]:
    """List the public data names that the classes of an object define."""
    names: list[str] = []
    for klass in reversed(type(obj).__mro__):
        if klass is object:
            continue
        for name, attr in vars(klass).items():
            keep = isinstance(attr, property) or not callable(attr)
            if keep and not name.startswith("_") and name not in names:
                names.append(name)
    return names


def _public_attributes(obj: Any) -> dict[str, Any]:
    """Read the public, non-callable attributes of an object (slots, properties, fields)."""
    names = _class_names(obj)
    names += [n for n in getattr(obj, "__dict__", {}) if not n.startswith("_") and n not in names]
    out: dict[str, Any] = {}
    for name in names:
        item = getattr(obj, name, None)  # an attribute that cannot be read gives None
        if not callable(item):
            out[name] = item
    return out


def _number(value: Any, notes: list[str]) -> Any:
    """Convert an int, a float or a fraction."""
    if isinstance(value, float):
        if math.isfinite(value):
            return value
        notes.append(NOTE)
        return "nan" if math.isnan(value) else ("inf" if value > 0 else "-inf")
    if isinstance(value, int):
        return int(value)
    return f"{value.numerator}/{value.denominator}"


def _is_number(value: Any) -> bool:
    """Tell whether a value is a number or a fraction-like object."""
    if isinstance(value, (int, float)):
        return True
    return hasattr(value, "numerator") and hasattr(value, "denominator") and not isinstance(value, type)


def _container(value: Any, depth: int, notes: list[str]) -> Any:
    """Convert a sequence, a mapping, a dataclass or an object."""
    fields = getattr(value, "_fields", None) if isinstance(value, tuple) else None
    if fields:
        return {k: _convert(getattr(value, k), depth + 1, notes) for k in fields}
    if isinstance(value, (bytes, bytearray)):
        return list(value)
    if isinstance(value, (list, tuple, set, frozenset)):
        return [_convert(v, depth + 1, notes) for v in value]
    if isinstance(value, dict):
        return {str(k): _convert(v, depth + 1, notes) for k, v in value.items()}
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return {f.name: _convert(getattr(value, f.name), depth + 1, notes) for f in dataclasses.fields(value)}
    attrs = _public_attributes(value)
    if attrs:
        return {k: _convert(v, depth + 1, notes) for k, v in attrs.items()}
    return {"type": type(value).__name__}


def _convert(value: Any, depth: int, notes: list[str]) -> Any:
    """Convert one value; a value below the depth limit becomes a short text."""
    if value is None or isinstance(value, (bool, str)):
        return value
    if isinstance(value, enum.Enum):
        return value.name
    if isinstance(value, complex):
        return {"re": _number(value.real, notes), "im": _number(value.imag, notes)}
    if _is_number(value):
        return _number(value, notes)
    if depth >= DEPTH_MAX:
        return "depth limit"
    return _container(value, depth, notes)


def _object_error() -> ToolError:
    """Return a fixed result error with no Python representation text."""
    return ToolError("ResultError", "result has an unsupported form or exceeds the result limits", field="result")


def _object_fields(value: Any, package: str) -> dict[str, Any]:
    """Read fields only from records belonging to the called library."""
    module = type(value).__module__
    if isinstance(value, type) or not package or not (module == package or module.startswith(package + ".")):
        raise _object_error()
    try:
        fields = getattr(value, "_fields", None) if isinstance(value, tuple) else None
        attrs = {name: getattr(value, name) for name in fields} if fields else _public_attributes(value)
    except Exception:  # noqa: BLE001 - library properties may fail; never expose their text
        raise _object_error() from None
    if not attrs:
        raise _object_error()
    return attrs


def _object_convert(item: Any, package: str, depth: int, count: list[int], notes: list[str]) -> Any:
    """Convert one bounded result value, refusing unsupported forms without representation text."""
    count[0] += 1
    if count[0] > 10000 or depth > DEPTH_MAX:
        raise _object_error()
    if isinstance(item, (bool, str)):
        return item
    if isinstance(item, (int, float)):
        return _number(item, notes)
    if isinstance(item, (list, tuple)) and not getattr(item, "_fields", None):
        return [_object_convert(v, package, depth + 1, count, notes) for v in item]
    attrs = item if isinstance(item, dict) else _object_fields(item, package)
    if not all(isinstance(k, str) for k in attrs):
        raise _object_error()
    return {k: _object_convert(v, package, depth + 1, count, notes) for k, v in attrs.items()}


def object_with_note(value: Any, package: str) -> tuple[Any, str | None]:
    """Show an object result only when it consists of JSON values or records of this package."""
    notes: list[str] = []
    out = _object_convert(value, package, 0, [0], notes)
    return out, (NOTE if notes else None)
