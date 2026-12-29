"""Read the type text of a Python stub and decide how a JSON input is checked."""

from __future__ import annotations

import ast
from typing import Any

SCALARS = {
    "float": "float",
    "int": "int",
    "str": "str",
    "bool": "bool",
    "Fraction": "int",
    "complex": "complex",
}
NUMBER_KINDS = ("float", "int", "complex")
DEPTH_MAX = 6
SEQUENCES = {"Sequence", "list", "tuple"}


def _alternatives(node: ast.expr) -> list[ast.expr]:
    """Split `a | b | c` into its parts."""
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
        return _alternatives(node.left) + _alternatives(node.right)
    return [node]


def _kind(node: ast.expr, classes: dict[str, Any], depth: int) -> str | None:
    """Return the input kind of a type node, or None when it has no JSON form."""
    parts = [p for p in _alternatives(node) if not (isinstance(p, ast.Constant) and p.value is None)]
    kinds = {_single(p, classes, depth) for p in parts}
    if len(kinds) == 1:
        return kinds.pop()
    if kinds <= {"float", "int", "complex"} and "complex" in kinds:
        return "complex"
    if kinds == {"float", "int"}:
        return "float"
    return None


def offered_constructors(info: dict[str, Any], classes: dict[str, Any], depth: int = 0) -> list[dict[str, Any]]:
    """Return the named constructors of a class that a JSON object can use.

    Each item is {name, params}. `params` keeps the arguments that have a JSON form. An argument with no JSON form
    is left out when it has a default; a constructor with such an argument and no default is not offered."""
    out = []
    for ctor in info.get("constructors", []):
        params = []
        for param in ctor["params"]:
            if input_kind(param["type"], classes, depth + 1) is not None:
                params.append(param)
            elif param["default"] is None:
                break
        else:
            out.append({"name": ctor["name"], "params": params})
    return out


def class_kind(name: str, classes: dict[str, Any], depth: int) -> str | None:
    """Return record:Name or enum:Name when the class is known and every field has a kind, else None."""
    info = classes.get(name)
    if not info or depth >= DEPTH_MAX:
        return None
    if info["kind"] == "enum":
        return f"enum:{name}" if info["members"] else None
    if info.get("constructors"):
        return f"record:{name}" if offered_constructors(info, classes, depth) else None
    for field in info["fields"]:
        if input_kind(field["type"], classes, depth + 1) is None:
            return None
    return f"record:{name}"


def _single(node: ast.expr, classes: dict[str, Any], depth: int) -> str | None:
    """Return the kind of a type that has no `|`."""
    if isinstance(node, ast.Name):
        return SCALARS.get(node.id) or class_kind(node.id, classes, depth)
    if (
        isinstance(node, ast.Subscript)
        and isinstance(node.value, ast.Name)
        and node.value.id == "Mapping"
        and ast.unparse(node.slice) == "(str, object)"
    ):
        return "mapping"
    if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name) and node.value.id in SEQUENCES:
        inner = node.slice
        if isinstance(inner, ast.Tuple):
            if len(inner.elts) == 2 and isinstance(inner.elts[1], ast.Constant) and inner.elts[1].value is ...:
                inner = inner.elts[0]
            else:
                return None
        sub = _kind(inner, classes, depth)
        if sub == "mapping":
            return "list:mapping"
        if sub in NUMBER_KINDS:
            return f"list:{sub}"
        if sub in ("list:float", "list:int", "list:complex"):
            return f"list2:{sub[5:]}"
    return None


def input_kind(type_text: str | None, classes: dict[str, Any] | None = None, depth: int = 0) -> str | None:
    """Return float, int, complex, str, bool, list:X, list2:X, record:Name, enum:Name, or None.

    `classes` maps a class name to {kind: record, fields: [...]} or {kind: enum, members: [...]}.
    """
    if not type_text:
        return None
    try:
        return _kind(ast.parse(type_text, mode="eval").body, classes or {}, depth)
    except SyntaxError:
        return None


def user_name(name: str) -> str:
    """Return the name for the user: no trailing underscore (`from_` is `from`)."""
    return name[:-1] if name.endswith("_") and len(name) > 1 else name


def analyse(python: dict[str, Any] | None) -> tuple[bool, str | None]:
    """Return (callable, reason) for the Python map of one function."""
    if python is None:
        return False, "the function is not in the Python package"
    for param in python["params"]:
        if input_kind(param["type"], python.get("classes")) is None:
            return False, f"the input {user_name(param['name'])} has the type {param['type']}, which has no JSON form"
    return True, None


EXAMPLE_VALUES = {"h0": 70.0, "om0": 0.3}


def example_json(kind: str, classes: dict[str, Any] | None = None, depth: int = 0) -> Any:
    """Return one example of the JSON form of an input kind."""
    classes = classes or {}
    if kind == "complex":
        return {"re": 1.0, "im": 2.0}
    if kind.startswith("enum:"):
        return classes[kind[5:]]["members"][0]
    if kind.startswith("record:") and depth < DEPTH_MAX and classes[kind[7:]].get("constructors"):
        ctor = offered_constructors(classes[kind[7:]], classes)[0]
        args = {}
        for param in ctor["params"]:
            if param["default"] is None:
                sub = input_kind(param["type"], classes) or "float"
                args[param["name"]] = EXAMPLE_VALUES.get(param["name"]) or example_json(sub, classes, depth + 1)
        return {ctor["name"]: args}
    if kind.startswith("record:") and depth < DEPTH_MAX:
        out = {}
        for field in classes[kind[7:]]["fields"]:
            sub = input_kind(field["type"], classes) or "float"
            out[field["name"]] = example_json(sub, classes, depth + 1)
        return out
    if kind.startswith("list2:"):
        return [[example_json(kind[6:], classes, depth + 1)]]
    if kind.startswith("list:"):
        return [example_json(kind[5:], classes, depth + 1)]
    return {"float": 1.0, "int": 1, "str": "text", "bool": True}.get(kind)


def class_fields(kind: str, classes: dict[str, Any] | None = None) -> list[dict[str, Any]] | list[str] | None:
    """Return the fields of a record kind (name, type, required), the members of an enum kind, else None.

    A list kind gives the answer of its item kind."""
    classes = classes or {}
    while kind.startswith("list"):
        kind = kind.split(":", 1)[1]
    if kind.startswith("enum:"):
        return list(classes[kind[5:]]["members"])
    if kind.startswith("record:") and classes[kind[7:]].get("constructors"):
        return [
            {
                "constructor": c["name"],
                "arguments": [
                    {"name": p["name"], "type": p["type"], "required": p["default"] is None} for p in c["params"]
                ],
            }
            for c in offered_constructors(classes[kind[7:]], classes)
        ]
    if kind.startswith("record:"):
        return [
            {"name": f["name"], "type": f["type"], "required": f["default"] is None}
            for f in classes[kind[7:]]["fields"]
        ]
    return None
