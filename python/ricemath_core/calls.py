"""Call a function of a pilot library with checked inputs."""

from __future__ import annotations

import keyword
import math
from typing import Any

from . import catalog
from .errors import ToolError
from .install import load_library

STRING_MAX = 200
NUMBER_MAX = 1e300


def check_value(name: str, value: Any) -> Any:
    """Check one input: a finite number within the limit, or a short text."""
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        raise ToolError("InputError", f"{name} must be a number or a short text", field=name)
    if isinstance(value, str):
        if len(value) > STRING_MAX:
            raise ToolError("LimitError", f"{name} is longer than {STRING_MAX} characters", field=name,
                            limit={"name": name, "max": STRING_MAX, "got": len(value)})
        return value
    if not math.isfinite(value):
        raise ToolError("InputError", f"{name} must be finite", field=name)
    if abs(value) > NUMBER_MAX:
        raise ToolError("LimitError", f"{name} is out of range", field=name,
                        limit={"name": name, "min": -NUMBER_MAX, "max": NUMBER_MAX, "got": value})
    return value


def call_function(library: str, function: str, inputs: dict[str, Any], variant: str | None = None) -> dict[str, Any]:
    """Call the Python function of a library and return {outputs, library, function, variant}."""
    row = catalog.find_function(library, function)
    variants = ["f64"]
    variant = variant or variants[0]
    if variant not in variants:
        raise ToolError("InputError", f"unknown variant {variant}", field="variant")
    if not isinstance(inputs, dict):
        raise ToolError("InputError", "inputs must be an object", field="inputs")
    names = catalog.parameter_names(row["signature"]) if row["signature"] else []
    for key in inputs:
        if key not in names and f"{key}_" not in names:
            raise ToolError("InputError", f"unknown input {key}", field=str(key)[:100])
    args = []
    for name in names:
        key = name
        if key not in inputs:
            raise ToolError("InputError", f"missing input {name}", field=name)
        args.append(check_value(name, inputs[key]))
    module = load_library(library)
    func = getattr(module, function, None)
    if func is None:
        raise ToolError("InputError", f"unknown function {function} in library {library}", field="function")
    try:
        result = func(*args)
    except Exception as exc:  # the library error becomes a structured answer
        raise ToolError(type(exc).__name__, str(exc).splitlines()[0][:200] if str(exc) else type(exc).__name__) from exc
    return {"outputs": {"result": {"value": result, "unit": None}}, "library": library, "function": function,
            "variant": variant}


def python_name(name: str) -> str:
    """Return the Python keyword argument name of an input name."""
    return f"{name}_" if keyword.iskeyword(name) else name
