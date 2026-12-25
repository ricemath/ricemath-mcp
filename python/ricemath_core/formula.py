"""Read a formula text and run it on uncertain values. The text is parsed and walked; it is never run as code."""

from __future__ import annotations

import ast
import math
from collections.abc import Mapping
from typing import Any

from .errors import ToolError

FORMULA_MAX = 500
NODES_MAX = 200
DEPTH_MAX = 40
FUNCTIONS = (
    "sqrt",
    "exp",
    "ln",
    "log10",
    "sin",
    "cos",
    "tan",
    "asin",
    "acos",
    "atan",
    "sinh",
    "cosh",
    "tanh",
    "abs",
)
_BINARY = (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow)


def _refuse(node: ast.AST | None, what: str) -> ToolError:
    """Return the InputError for a form that is not allowed, with its position."""
    col = getattr(node, "col_offset", 0) + 1
    return ToolError("InputError", f"formula: {what} at position {col}", field="formula")


def _number(node: ast.AST) -> float | None:
    """Return the value of a number node, or None when the node is not a number."""
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return float(node.value)
    return None


def parse_formula(text: Any, names: Mapping[str, Any] | set[str] | list[str]) -> ast.Expression:
    """Parse and check a formula; return the tree or raise an InputError with the field formula."""
    if not isinstance(text, str) or not 1 <= len(text) <= FORMULA_MAX:
        raise ToolError(
            "LimitError",
            f"formula must have 1 to {FORMULA_MAX} characters",
            field="formula",
            limit={
                "name": "formula",
                "min": 1,
                "max": FORMULA_MAX,
                "got": len(text) if isinstance(text, str) else None,
            },
        )
    try:
        tree = ast.parse(text.strip(), mode="eval")
    except (SyntaxError, ValueError, RecursionError, MemoryError) as exc:
        raise ToolError("InputError", "formula: the text is not a formula", field="formula") from exc
    known = set(names)
    count = [0]
    _check(tree.body, known, 1, count)
    return tree


def _check(node: ast.AST, known: set[str], depth: int, count: list[int]) -> None:
    """Check one node and its children against the allowed forms."""
    count[0] += 1
    if count[0] > NODES_MAX:
        raise _limit("nodes", NODES_MAX, count[0])
    if depth > DEPTH_MAX:
        raise _limit("depth", DEPTH_MAX, depth)
    if _number(node) is not None:
        return
    if isinstance(node, ast.Name):
        if node.id not in known and node.id != "pi":
            raise _refuse(node, f"unknown name {node.id}")
        return
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        _check(node.operand, known, depth + 1, count)
        return
    if isinstance(node, ast.BinOp) and isinstance(node.op, _BINARY):
        if isinstance(node.op, ast.Pow):
            _check_exponent(node.right, known)
        _check(node.left, known, depth + 1, count)
        _check(node.right, known, depth + 1, count)
        return
    if isinstance(node, ast.Call):
        _check_call(node, known, depth, count)
        return
    raise _refuse(node, f"{type(node).__name__} is not allowed")


def _check_exponent(exponent: ast.AST, known: set[str]) -> None:
    """An exponent must be a number or an input."""
    if _number(exponent) is None and not (isinstance(exponent, ast.Name) and exponent.id in known):
        raise _refuse(exponent, "an exponent must be a number or an input")


def _check_call(node: ast.Call, known: set[str], depth: int, count: list[int]) -> None:
    """Check a call: a listed function with one argument and no keyword."""
    if not isinstance(node.func, ast.Name):
        raise _refuse(node, "only a plain function name may be called")
    if node.func.id == "log":
        raise _refuse(node, "log is not accepted; say ln or log10")
    if node.func.id not in FUNCTIONS:
        raise _refuse(node, f"unknown function {node.func.id}")
    if node.keywords or len(node.args) != 1 or isinstance(node.args[0], ast.Starred):
        raise _refuse(node, f"{node.func.id} takes one argument")
    _check(node.args[0], known, depth + 1, count)


def _limit(name: str, maximum: int, got: int) -> ToolError:
    """Return the LimitError for a formula that is too large or too deep."""
    return ToolError(
        "LimitError",
        f"formula has too many {name}: the most is {maximum}",
        field="formula",
        limit={"name": f"formula {name}", "min": 1, "max": maximum, "got": got},
    )


def evaluate(tree: ast.Expression, values: Mapping[str, Any], make_constant: Any) -> Any:
    """Walk a checked tree on uncertain values. make_constant(x) turns a number into an exact value."""
    return _eval(tree.body, values, make_constant)


def _eval(node: ast.AST, values: Mapping[str, Any], const: Any) -> Any:
    """Compute one node."""
    number = _number(node)
    if number is not None:
        return const(number)
    if isinstance(node, ast.Name):
        return const(math.pi) if node.id == "pi" and node.id not in values else values[node.id]
    if isinstance(node, ast.UnaryOp):
        operand = _eval(node.operand, values, const)
        return -operand if isinstance(node.op, ast.USub) else operand
    if isinstance(node, ast.BinOp):
        return _binary(node, values, const)
    if isinstance(node, ast.Call):
        arg = _eval(node.args[0], values, const)
        return getattr(arg, node.func.id)()  # type: ignore[attr-defined]
    raise _refuse(node, "not allowed")


def _binary(node: ast.BinOp, values: Mapping[str, Any], const: Any) -> Any:
    """Compute + - * / and powers; an integer exponent uses powi."""
    left = _eval(node.left, values, const)
    if isinstance(node.op, ast.Pow):
        exponent = _number(node.right)
        if exponent is not None and exponent == int(exponent) and abs(exponent) <= 2**31 - 1:
            return left.powi(int(exponent))
        return left.pow(_eval(node.right, values, const))
    right = _eval(node.right, values, const)
    if isinstance(node.op, ast.Add):
        return left + right
    if isinstance(node.op, ast.Sub):
        return left - right
    if isinstance(node.op, ast.Mult):
        return left * right
    return left / right
