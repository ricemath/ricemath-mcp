"""Call a function of a pilot library with checked inputs."""

from __future__ import annotations

import math
from collections.abc import Callable
from typing import Any

from . import catalog, withdrawn
from .errors import ToolError
from .install import load_library
from .jsonform import object_with_note, with_note
from .typeform import input_kind, offered_constructors, user_name

STRING_MAX = 200
NUMBER_MAX = 1e300
LIST_MAX = 10000
MAPPING_DEPTH_MAX = 4
MAPPING_ENTRIES_MAX = 1000
Resolver = Callable[[str], Any]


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


def _check_number(name: str, value: Any, kind: str, counter: list[int]) -> Any:
    """Check a number input of kind float or int."""
    if isinstance(value, (str, bool, list, dict)) or value is None:
        raise _type_error(name, "a number")
    value = check_value(name, value)
    counter[0] += 1
    if kind == "int":
        if isinstance(value, float) and not value.is_integer():
            raise _type_error(name, "an integer")
        return int(value)
    return value


def _check_complex(name: str, value: Any, counter: list[int]) -> complex:
    """Check a complex input: a number (the real part) or an object {re, im}."""
    if isinstance(value, dict):
        for key in value:
            if key not in ("re", "im"):
                raise ToolError(
                    "InputError", f"unknown part {key} of {name}: use re and im", field=f"{name}.{key}"[:100]
                )
        if "re" not in value:
            raise ToolError("InputError", f"missing part re of {name}", field=f"{name}.re")
        re = _check_number(f"{name}.re", value["re"], "float", counter)
        im = _check_number(f"{name}.im", value.get("im", 0.0), "float", counter)
        return complex(re, im)
    return complex(_check_number(name, value, "float", counter), 0.0)


def _check_enum(name: str, value: Any, cls: str, classes: dict[str, Any], resolve: Resolver | None) -> Any:
    """Check an enum input: the name of one member."""
    members = classes[cls]["members"]
    if not isinstance(value, str) or value not in members:
        raise _type_error(name, f"one of the member names of {cls}: {', '.join(members)}")
    return getattr(resolve(cls), value) if resolve else value


def _check_record(
    name: str, value: Any, cls: str, classes: dict[str, Any], counter: list[int], resolve: Resolver | None
) -> Any:
    """Check a record input: an object with the fields of the class."""
    if not isinstance(value, dict):
        raise _type_error(name, f"an object of the type {cls}")
    if classes[cls].get("constructors"):
        return _check_constructor(name, value, cls, classes, counter, resolve)
    fields = classes[cls]["fields"]
    known = {f["name"] for f in fields}
    for key in value:
        if key not in known:
            raise ToolError("InputError", f"unknown field {key} of {cls}", field=f"{name}.{key}"[:100])
    kwargs: dict[str, Any] = {}
    for field in fields:
        path = f"{name}.{field['name']}"
        if field["name"] not in value:
            if field["default"] is None:
                raise ToolError("InputError", f"missing field {field['name']} of {cls}", field=path)
            continue
        kind = input_kind(field["type"], classes) or "float"
        kwargs[field["name"]] = check_typed(path, value[field["name"]], kind, counter, classes, resolve)
    if resolve is None:
        return kwargs
    try:
        return resolve(cls)(**kwargs)
    except Exception as exc:  # the class refuses the values
        raise ToolError("InputError", f"{name} is not a valid {cls}: {str(exc)[:150]}", field=name) from exc


def _check_arguments(
    path: str,
    args: dict[str, Any],
    params: list[dict],
    label: str,
    counter: list[int],
    classes: dict[str, Any],
    resolve: Resolver | None,
) -> dict[str, Any]:
    """Check the arguments of a named constructor against its parameters."""
    for key in args:
        if key not in {p["name"] for p in params}:
            raise ToolError("InputError", f"unknown argument {key} of {label}", field=f"{path}.{key}"[:100])
    kwargs: dict[str, Any] = {}
    for param in params:
        arg_path = f"{path}.{param['name']}"
        if param["name"] not in args:
            if param["default"] is None:
                raise ToolError("InputError", f"missing argument {param['name']} of {label}", field=arg_path)
            continue
        kind = input_kind(param["type"], classes) or "float"
        kwargs[param["name"]] = check_typed(arg_path, args[param["name"]], kind, counter, classes, resolve)
    return kwargs


def _check_constructor(
    name: str, value: Any, cls: str, classes: dict[str, Any], counter: list[int], resolve: Resolver | None
) -> Any:
    """Check a record that has named constructors: an object with one key, the constructor, and its arguments."""
    offered = {c["name"]: c for c in offered_constructors(classes[cls], classes)}
    if not isinstance(value, dict) or len(value) != 1:
        raise _type_error(name, f"an object with one key, the constructor of {cls}: {', '.join(offered)}")
    ((ctor_name, args),) = value.items()
    path = f"{name}.{ctor_name}"[:100]
    if ctor_name not in offered:
        raise ToolError("InputError", f"unknown constructor {ctor_name} of {cls}: use {', '.join(offered)}", field=path)
    if not isinstance(args, dict):
        raise _type_error(path, "an object of the arguments")
    kwargs = _check_arguments(path, args, offered[ctor_name]["params"], f"{cls}.{ctor_name}", counter, classes, resolve)
    if resolve is None:
        return {ctor_name: kwargs}
    try:
        return getattr(resolve(cls), ctor_name)(**kwargs)
    except Exception as exc:  # the class refuses the values
        raise ToolError("InputError", f"{name} is not a valid {cls}: {str(exc)[:150]}", field=name) from exc


def _check_mapping_json(
    name: str, value: Any, counter: list[int], depth: int = 0, entries: list[int] | None = None
) -> Any:
    """Check JSON values with four container levels and at most 1000 entries in total."""
    entries = entries if entries is not None else [0]
    if isinstance(value, (dict, list)):
        if depth >= MAPPING_DEPTH_MAX:
            raise ToolError(
                "LimitError",
                "mapping nesting exceeds four levels",
                field=name,
                limit={"name": "depth", "max": MAPPING_DEPTH_MAX, "got": depth + 1},
            )
        entries[0] += len(value)
        if entries[0] > MAPPING_ENTRIES_MAX:
            raise ToolError(
                "LimitError",
                "mapping has more than 1000 entries",
                field=name,
                limit={"name": "entries", "max": MAPPING_ENTRIES_MAX, "got": entries[0]},
            )
        if isinstance(value, dict):
            out = {}
            for key, item in value.items():
                if not isinstance(key, str):
                    raise _type_error(name, "an object with text keys")
                check_value(name, key)
                out[key] = _check_mapping_json(f"{name}.{key}"[:100], item, counter, depth + 1, entries)
            return out
        return [
            _check_mapping_json(f"{name}[{i}]"[:100], item, counter, depth + 1, entries) for i, item in enumerate(value)
        ]
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return check_value(name, value)
    return _check_number(name, value, "float", counter)


def _check_mapping(name: str, value: Any, kind: str, counter: list[int]) -> Any:
    """Check the outer mapping form before checking its bounded JSON contents."""
    if kind == "mapping" and not isinstance(value, dict):
        raise _type_error(name, "an object with text keys")
    if kind == "list:mapping":
        if not isinstance(value, list):
            raise _type_error(name, "a list of objects with text keys")
        if len(value) > MAPPING_ENTRIES_MAX:
            return _check_mapping_json(name, value, counter)
        for i, item in enumerate(value):
            if not isinstance(item, dict):
                raise _type_error(f"{name}[{i}]", "an object with text keys")
    return _check_mapping_json(name, value, counter)


def _check_scalar(name: str, value: Any, kind: str) -> Any:
    """Check a text or boolean input without accepting numbers as booleans."""
    if kind == "str":
        if not isinstance(value, str):
            raise _type_error(name, "a text")
        return check_value(name, value)
    if not isinstance(value, bool):
        raise _type_error(name, "true or false")
    return value


def check_typed(
    name: str,
    value: Any,
    kind: str,
    counter: list[int],
    classes: dict[str, Any] | None = None,
    resolve: Resolver | None = None,
) -> Any:
    """Check one input against its kind. Numbers in lists and records are counted in `counter`.

    `classes` is the class table of the function; `resolve` gives the Python class of a name
    (with none, a record is returned as a dict and an enum as its member name).
    """
    classes = classes or {}
    if kind in ("mapping", "list:mapping"):
        return _check_mapping(name, value, kind, counter)
    if kind in ("float", "int"):
        return _check_number(name, value, kind, counter)
    if kind == "complex":
        return _check_complex(name, value, counter)
    if kind in ("str", "bool"):
        return _check_scalar(name, value, kind)
    if kind.startswith("record:"):
        return _check_record(name, value, kind[7:], classes, counter, resolve)
    if kind.startswith("enum:"):
        return _check_enum(name, value, kind[5:], classes, resolve)
    if not isinstance(value, list):
        raise _type_error(name, "a list" if kind.startswith("list:") else "a list of lists")
    inner = "list:" + kind[6:] if kind.startswith("list2:") else kind[5:]
    return [check_typed(name, item, inner, counter, classes, resolve) for item in value]


def count_numbers(value: Any) -> int:
    """Count the numbers in a value that may be nested lists and records."""
    if isinstance(value, list):
        return sum(count_numbers(item) for item in value)
    if isinstance(value, dict):
        return sum(count_numbers(item) for item in value.values())
    return 1 if isinstance(value, (int, float)) and not isinstance(value, bool) else 0


def _check_names(inputs: Any, params: list[dict[str, Any]]) -> None:
    """Check the shape of inputs, the names, and the count of numbers."""
    if not isinstance(inputs, dict):
        raise ToolError("InputError", "inputs must be an object", field="inputs")
    known = {user_name(p["name"]) for p in params} | {p["name"] for p in params}
    for key in inputs:
        if key not in known:
            raise ToolError("InputError", f"unknown input {key}", field=str(key)[:100])
    for param in params:
        kind = input_kind(param["type"])
        key = user_name(param["name"]) if user_name(param["name"]) in inputs else param["name"]
        if kind in ("mapping", "list:mapping") and key in inputs:
            check_typed(key, inputs[key], kind, [0])
    total = sum(count_numbers(v) for v in inputs.values())
    if total > LIST_MAX:
        raise ToolError(
            "LimitError",
            f"more than {LIST_MAX} numbers in one call",
            field="inputs",
            limit={"name": "numbers", "max": LIST_MAX, "got": total},
        )


def _find_target(library: str, function: str, variant: str) -> Any:
    """Return the Python function for the variant, or raise."""
    func = getattr(load_library(library), f"{function}_f32" if variant == "f32" else function, None)
    if func is None:
        if variant == "f32":
            raise ToolError("InputError", f"{function} has no f32 variant", field="variant")
        raise ToolError("InputError", f"unknown function {function} in library {library}", field="function")
    return func


def _resolver(library: str) -> Resolver:
    """Return a function that gives a class of the library package by its name."""

    def resolve(cls: str) -> Any:
        """Find the class in the package, or in its native module."""
        module = load_library(library)
        found = getattr(module, cls, None)
        if found is None:
            found = getattr(getattr(module, "_native_pyo3", None), cls, None)
        if found is None:
            raise ToolError("InputError", f"the class {cls} is not in the installed package", field="function")
        return found

    return resolve


def _bind(
    params: list[dict[str, Any]], inputs: dict[str, Any], classes: dict[str, Any] | None = None, library: str = ""
) -> dict[str, Any]:
    """Check each input and return the keyword arguments."""
    resolve = _resolver(library) if library else None
    args: dict[str, Any] = {}
    counter = [0]
    for param in params:
        name = user_name(param["name"])
        key = name if name in inputs else param["name"]
        if key not in inputs:
            if param["default"] is None:
                raise ToolError("InputError", f"missing input {name}", field=name)
            continue
        kind = input_kind(param["type"], classes) or "float"
        args[param["name"]] = check_typed(name, inputs[key], kind, counter, classes, resolve)
    return args


def call_function(library: str, function: str, inputs: dict[str, Any], variant: str | None = None) -> dict[str, Any]:
    """Call the Python function of a library and return {outputs, library, function, variant}."""
    row = catalog.find_function(library, function)
    withdrawn.check(library, function, inputs if isinstance(inputs, dict) else None)
    variant = variant or "f64"
    if variant not in ("f64", "f32"):
        raise ToolError("InputError", f"unknown variant {variant}", field="variant")
    params_all = row["python"]
    can_call, reason = catalog.callable_state(library, function, params_all)
    if not can_call:
        raise ToolError("InputError", f"{function} cannot be called: {reason}", field="function")
    params = params_all["params"]
    _check_names(inputs, params)
    func = _find_target(library, function, variant)
    args = _bind(params, inputs, params_all.get("classes"), library)
    try:
        result = func(**args)
    except Exception as exc:  # the library error becomes a structured answer
        raise ToolError(type(exc).__name__, str(exc).splitlines()[0][:200] if str(exc) else type(exc).__name__) from exc
    if params_all.get("returns") == "object":
        value, note = object_with_note(result, getattr(load_library(library), "__name__", ""))
    else:
        value, note = with_note(result)
    outcome: dict[str, Any] = {"value": value, "unit": None}
    if note:
        outcome["note"] = note
    answer: dict[str, Any] = {
        "outputs": {"result": outcome},
        "library": library,
        "function": function,
        "variant": variant,
    }
    if row["entry"].get("notice"):
        answer["notice"] = row["entry"]["notice"]
    return answer
