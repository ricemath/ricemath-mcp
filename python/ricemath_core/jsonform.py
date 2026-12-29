"""Turn a Python result into plain JSON: no repr, a depth limit of 6, finite numbers only."""

from __future__ import annotations

import dataclasses
import enum
import math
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


def object_with_note(value: Any, package: str) -> tuple[Any, str | None]:
    """Show an object result only when it consists of JSON values or records of this package."""
    notes: list[str] = []
    count = [0]

    def convert(item: Any, depth: int) -> Any:
        """Check one result value without using its representation in an error."""
        from .errors import ToolError

        def refuse() -> ToolError:
            """Return a fixed error with no Python representation text."""
            return ToolError(
                "ResultError", "result has an unsupported form or exceeds the result limits", field="result"
            )

        count[0] += 1
        if count[0] > 10000 or depth > DEPTH_MAX:
            raise refuse()
        if isinstance(item, (bool, str)):
            return item
        if isinstance(item, (int, float)):
            return _number(item, notes)
        if isinstance(item, (list, tuple)) and not getattr(item, "_fields", None):
            return [convert(v, depth + 1) for v in item]
        if isinstance(item, dict):
            if not all(isinstance(k, str) for k in item):
                raise refuse()
            return {k: convert(v, depth + 1) for k, v in item.items()}
        module = type(item).__module__
        if not isinstance(item, type) and package and (module == package or module.startswith(package + ".")):
            try:
                attrs = _public_attributes(item)
                if isinstance(item, tuple) and getattr(item, "_fields", None):
                    attrs = {name: getattr(item, name) for name in item._fields}
            except Exception:  # noqa: BLE001 - library properties may fail; never expose their text
                raise refuse() from None
            if attrs:
                return {k: convert(v, depth + 1) for k, v in attrs.items()}
        raise refuse()

    out = convert(value, 0)
    return out, (NOTE if notes else None)
