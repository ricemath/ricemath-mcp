"""Read the type text of a Python stub and decide how a JSON input is checked."""

from __future__ import annotations

import ast
from typing import Any

SCALARS = {"float": "float", "int": "int", "str": "str", "bool": "bool", "Fraction": "int"}
SEQUENCES = {"Sequence", "list", "tuple"}


def _alternatives(node: ast.expr) -> list[ast.expr]:
    """Split `a | b | c` into its parts."""
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
        return _alternatives(node.left) + _alternatives(node.right)
    return [node]


def _kind(node: ast.expr) -> str | None:
    """Return the input kind of a type node, or None when it has no JSON form."""
    parts = [p for p in _alternatives(node) if not (isinstance(p, ast.Constant) and p.value is None)]
    kinds = {_single(p) for p in parts}
    if len(kinds) == 1:
        return kinds.pop()
    if kinds == {"float", "int"}:
        return "float"
    return None


def _single(node: ast.expr) -> str | None:
    """Return the kind of a type that has no `|`."""
    if isinstance(node, ast.Name):
        return SCALARS.get(node.id)
    if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name) and node.value.id in SEQUENCES:
        inner = node.slice
        if isinstance(inner, ast.Tuple):
            if len(inner.elts) == 2 and isinstance(inner.elts[1], ast.Constant) and inner.elts[1].value is ...:
                inner = inner.elts[0]
            else:
                return None
        sub = _kind(inner)
        if sub in ("float", "int"):
            return f"list:{sub}"
        if sub in ("list:float", "list:int"):
            return f"list2:{sub[5:]}"
    return None


def input_kind(type_text: str | None) -> str | None:
    """Return float, int, str, bool, list:float, list:int, list2:float, list2:int, or None."""
    if not type_text:
        return None
    try:
        return _kind(ast.parse(type_text, mode="eval").body)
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
        if input_kind(param["type"]) is None:
            return False, f"the input {user_name(param['name'])} has the type {param['type']}, which has no JSON form"
    return True, None
