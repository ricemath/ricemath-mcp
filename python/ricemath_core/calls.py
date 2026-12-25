"""Call a function of a pilot library with checked inputs."""

from __future__ import annotations

import math
from typing import Any

from . import catalog
from .errors import ToolError
from .install import load_library
from .jsonform import with_note
from .typeform import analyse, input_kind, user_name

STRING_MAX = 200
NUMBER_MAX = 1e300
LIST_MAX = 10000


def check_value(name: str, value: Any) -> Any:
    """Check one input: a finite number within the limit, or a short text."""
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        raise ToolError("InputError", f"{name} must be a number or a short text", field=name)
    if isinstance(value, str):
        if len(value) > STRING_MAX:
            raise ToolError(
                "LimitError",
                f"{name} is longer than {STRING_MAX} characters",
                field=name,
                limit={"name": name, "max": STRING_MAX, "got": len(value)},
            )
        return value
    if not math.isfinite(value):
        raise ToolError("InputError", f"{name} must be finite", field=name)
    if abs(value) > NUMBER_MAX:
        raise ToolError(
            "LimitError",
            f"{name} is out of range",
            field=name,
            limit={"name": name, "min": -NUMBER_MAX, "max": NUMBER_MAX, "got": value},
        )
    return value


def _type_error(name: str, expected: str) -> ToolError:
    """Return the InputError for a value of the wrong type."""
    return ToolError("InputError", f"{name} must be {expected}", field=name)


def check_typed(name: str, value: Any, kind: str, counter: list[int]) -> Any:
    """Check one input against its kind. Numbers in lists are counted in `counter`."""
    if kind in ("float", "int"):
        if isinstance(value, str) or isinstance(value, (bool, list, dict)) or value is None:
            raise _type_error(name, "a number")
        value = check_value(name, value)
        counter[0] += 1
        if kind == "int":
            if isinstance(value, float) and not value.is_integer():
                raise _type_error(name, "an integer")
            return int(value)
        return value
    if kind == "str":
        if not isinstance(value, str):
            raise _type_error(name, "a text")
        return check_value(name, value)
    if kind == "bool":
        if not isinstance(value, bool):
            raise _type_error(name, "true or false")
        return value
    if not isinstance(value, list):
        raise _type_error(name, "a list" if kind.startswith("list:") else "a list of lists")
    if kind.startswith("list2:"):
        return [check_typed(name, item, "list:" + kind[6:], counter) for item in value]
    return [check_typed(name, item, kind[5:], counter) for item in value]


def count_numbers(value: Any) -> int:
    """Count the numbers in a value that may be nested lists."""
    if isinstance(value, list):
        return sum(count_numbers(item) for item in value)
    return 1 if isinstance(value, (int, float)) and not isinstance(value, bool) else 0


def call_function(library: str, function: str, inputs: dict[str, Any], variant: str | None = None) -> dict[str, Any]:
    """Call the Python function of a library and return {outputs, library, function, variant}."""
    row = catalog.find_function(library, function)
    variant = variant or "f64"
    if variant not in ("f64", "f32"):
        raise ToolError("InputError", f"unknown variant {variant}", field="variant")
    if not isinstance(inputs, dict):
        raise ToolError("InputError", "inputs must be an object", field="inputs")
    can_call, reason = analyse(row["python"])
    if not can_call:
        raise ToolError("InputError", f"{function} cannot be called: {reason}", field="function")
    params = row["python"]["params"]
    known = {user_name(p["name"]) for p in params} | {p["name"] for p in params}
    for key in inputs:
        if key not in known:
            raise ToolError("InputError", f"unknown input {key}", field=str(key)[:100])
    total = sum(count_numbers(v) for v in inputs.values())
    if total > LIST_MAX:
        raise ToolError(
            "LimitError",
            f"more than {LIST_MAX} numbers in one call",
            field="inputs",
            limit={"name": "numbers", "max": LIST_MAX, "got": total},
        )
    module = load_library(library)
    target = f"{function}_f32" if variant == "f32" else function
    func = getattr(module, target, None)
    if func is None:
        if variant == "f32":
            raise ToolError("InputError", f"{function} has no f32 variant", field="variant")
        raise ToolError("InputError", f"unknown function {function} in library {library}", field="function")
    args: dict[str, Any] = {}
    counter = [0]
    for param in params:
        name = user_name(param["name"])
        key = name if name in inputs else param["name"]
        if key not in inputs:
            if param["default"] is None:
                raise ToolError("InputError", f"missing input {name}", field=name)
            continue
        args[param["name"]] = check_typed(name, inputs[key], input_kind(param["type"]) or "float", counter)
    try:
        result = func(**args)
    except Exception as exc:  # the library error becomes a structured answer
        raise ToolError(type(exc).__name__, str(exc).splitlines()[0][:200] if str(exc) else type(exc).__name__) from exc
    value, note = with_note(result)
    outcome: dict[str, Any] = {"value": value, "unit": None}
    if note:
        outcome["note"] = note
    return {
        "outputs": {"result": outcome},
        "library": library,
        "function": function,
        "variant": variant,
    }
