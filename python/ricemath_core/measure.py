"""The named measurement tools: units, dimensions and uncertainty. Each calls a pilot library."""

from __future__ import annotations

import math
from fractions import Fraction
from typing import Any

from .calls import check_value
from .errors import ToolError
from .install import load_library

UNIT_MAX = 64
PI_VARIABLES_MAX = 20
BUDGET_MAX = 50
DEFAULT_PROBABILITY = 0.95
FUNCTIONS = ("x_times_x", "x_minus_x", "x_over_x", "cos_x", "sqrt_x")


def _text(name: str, value: Any) -> str:
    """Check a short unit text of 1 to 64 characters."""
    if not isinstance(value, str) or not 1 <= len(value) <= UNIT_MAX:
        got = len(value) if isinstance(value, str) else None
        raise ToolError(
            "LimitError",
            f"{name} must have 1 to {UNIT_MAX} characters",
            field=name,
            limit={"name": name, "min": 1, "max": UNIT_MAX, "got": got},
        )
    return value


def _number(name: str, value: Any) -> float:
    """Check a finite number input."""
    return float(check_value(name, value)) if not isinstance(value, str) else _bad_number(name)


def _bad_number(name: str) -> float:
    """Raise the error for a text where a number is needed."""
    raise ToolError("InputError", f"{name} must be a number", field=name)


def _parse(text: str, field: str) -> Any:
    """Parse a unit text with units-glue; a library error names the field."""
    glue = load_library("units-glue")
    try:
        return glue.parse_unit(text)
    except Exception as exc:
        raise ToolError(type(exc).__name__, f"{field} is not a known unit: {text}", field=field) from exc


def _dimension_text(exponents: Any) -> str:
    """Return the dimension of unit exponents as text, such as `M L^-1 T^-2`."""
    return load_library("dimensional").format_dimension(tuple(exponents), 64).strip()


def convert_units(value: float, from_unit: str, to_unit: str) -> dict[str, Any]:
    """Convert a number between two units: {value, unit, text}."""
    number = _number("value", value)
    src, dst = _text("from_unit", from_unit), _text("to_unit", to_unit)
    glue = load_library("units-glue")
    a, b = _parse(src, "from_unit"), _parse(dst, "to_unit")
    try:
        out = glue.convert(number, a, b)
    except Exception as exc:
        name = type(exc).__name__
        message = (
            f"cannot convert from {_dimension_text(a.exponents)} to {_dimension_text(b.exponents)}"
            if name == "DimensionMismatchError"
            else f"conversion failed: {name}"
        )
        raise ToolError(name, message, field="to_unit", unit=dst) from exc
    unit = glue.symbol_of(b)
    return {"value": out, "unit": unit, "text": f"{number} {src} = {out} {unit}"}


def parse_unit(text: str) -> dict[str, Any]:
    """Parse a unit text: {unit, dimension, factor_to_si}."""
    glue = load_library("units-glue")
    unit = _parse(_text("text", text), "text")
    return {
        "unit": glue.symbol_of(unit),
        "dimension": _dimension_text(unit.exponents),
        "factor_to_si": glue.factor_value(unit),
    }


def check_dimensions(expression_a: str, expression_b: str) -> dict[str, Any]:
    """Say whether two unit texts have the same dimension: {same, dimension_a, dimension_b}."""
    a = _parse(_text("expression_a", expression_a), "expression_a")
    b = _parse(_text("expression_b", expression_b), "expression_b")
    return {
        "same": tuple(a.exponents) == tuple(b.exponents),
        "dimension_a": _dimension_text(a.exponents),
        "dimension_b": _dimension_text(b.exponents),
    }


def _fraction_text(value: Fraction) -> int | str:
    """Return an exponent as an integer, or as a text `n/d`."""
    return int(value) if value.denominator == 1 else f"{value.numerator}/{value.denominator}"


def _dimension_vector(name: str, dimension: Any) -> tuple[int, ...]:
    """Return the seven exponents of a dimension given as text or as seven integers."""
    dim = load_library("dimensional")
    if isinstance(dimension, str):
        try:
            return tuple(dim.parse_dimension(_text(f"{name}.dimension", dimension)))
        except ToolError:
            raise
        except Exception as exc:
            raise ToolError(type(exc).__name__, f"{name} has a bad dimension", field="variables") from exc
    ok = isinstance(dimension, (list, tuple)) and len(dimension) == 7
    if not ok or not all(isinstance(x, int) and not isinstance(x, bool) for x in dimension):
        raise ToolError("InputError", f"{name}: dimension must be a text or 7 integers", field="variables")
    return tuple(dimension)


def pi_groups(variables: list[dict[str, Any]], repeating: list[str]) -> dict[str, Any]:
    """Return the dimensionless groups: {groups: [{name, exponents}]}."""
    if not isinstance(variables, list) or not 1 <= len(variables) <= PI_VARIABLES_MAX:
        raise ToolError(
            "LimitError",
            "variables must have 1 to 20 items",
            field="variables",
            limit={
                "name": "variables",
                "min": 1,
                "max": PI_VARIABLES_MAX,
                "got": len(variables) if isinstance(variables, list) else None,
            },
        )
    names, dims = [], []
    for item in variables:
        if not isinstance(item, dict) or not isinstance(item.get("name"), str) or "dimension" not in item:
            raise ToolError("InputError", "each variable needs a name and a dimension", field="variables")
        names.append(item["name"])
        dims.append(_dimension_vector(item["name"], item["dimension"]))
    if not isinstance(repeating, list) or len(repeating) > len(names) or any(r not in names for r in repeating):
        raise ToolError("InputError", "repeating must name some of the variables", field="repeating")
    if len(set(repeating)) != len(repeating) or len(set(names)) != len(names):
        raise ToolError("InputError", "names must be distinct", field="repeating")
    dim = load_library("dimensional")
    try:
        rows = dim.pi_groups(tuple(dims), [names.index(r) for r in repeating], len(names))
    except Exception as exc:
        raise ToolError(
            type(exc).__name__, "the repeating set is not valid for these variables", field="repeating"
        ) from exc
    groups = [
        {"name": f"pi_{i + 1}", "exponents": {n: _fraction_text(Fraction(e)) for n, e in zip(names, row, strict=True)}}
        for i, row in enumerate(rows)
    ]
    return {"groups": groups}


def uncertainty_budget(components: list[dict[str, Any]], unit: str | None = None) -> dict[str, Any]:
    """Combine standard uncertainties; a component may have `sensitivity` (default 1)."""
    if not isinstance(components, list) or not 1 <= len(components) <= BUDGET_MAX:
        raise ToolError(
            "LimitError",
            "components must have 1 to 50 items",
            field="components",
            limit={
                "name": "components",
                "min": 1,
                "max": BUDGET_MAX,
                "got": len(components) if isinstance(components, list) else None,
            },
        )
    result_text = _text("unit", unit) if unit is not None else None
    if result_text is None:
        first = next((item for item in components if isinstance(item, dict) and "unit" in item), None)
        if first is not None:
            result_text = _text("unit", first["unit"])
    result = _parse(result_text, "unit") if result_text is not None else None
    rows = [_budget_row(i, item, result, result_text) for i, item in enumerate(components)]
    c_list = [row["c"] for row in rows]
    u_list = [row["u"] for row in rows]
    gum = load_library("gum")
    try:
        combined = gum.combined_standard_uncertainty(c_list, u_list)
        factor = gum.coverage_factor(DEFAULT_PROBABILITY, math.inf)
        expanded = gum.expanded_uncertainty(combined, DEFAULT_PROBABILITY, math.inf)
        shares = [None] * len(rows) if combined == 0 else _shares(c_list, u_list)
    except Exception as exc:
        raise ToolError(type(exc).__name__, "the budget could not be computed", field="components") from exc
    out_rows = [
        {
            "name": row["name"],
            "contribution": abs(row["c"]) * row["u"],
            "share": share,
        }
        for row, share in zip(rows, shares, strict=True)
    ]
    return {
        "combined_standard_uncertainty": combined,
        "coverage_factor": factor,
        "expanded_uncertainty": expanded,
        "unit": result_text,
        "components": out_rows,
    }


_COMPONENT_KEYS = ("name", "std_dev", "sensitivity", "unit", "sensitivity_unit")


def glue_symbol(parsed: Any) -> str | None:
    """Return the symbol of a parsed unit, or None when there is no unit."""
    return None if parsed is None else load_library("units-glue").symbol_of(parsed)


def _exponents(parsed: Any) -> tuple[int, ...]:
    """Return the exponents of a parsed unit; no unit is dimensionless."""
    return (0,) * 7 if parsed is None else tuple(parsed.exponents)


def _factor(parsed: Any) -> float:
    """Return the factor of a unit to SI; an affine unit uses its scale only, never its offset."""
    if parsed is None:
        return 1.0
    glue = load_library("units-glue")
    try:
        return float(glue.factor_value(parsed))
    except Exception:
        return float(Fraction(parsed.factor_num, parsed.factor_den))


def _budget_row(index: int, item: Any, result: Any, result_text: str | None) -> dict[str, Any]:
    """Turn one component into c (sensitivity in SI) and u (std_dev in the result unit), with its unit."""
    if not isinstance(item, dict) or "std_dev" not in item:
        raise ToolError("InputError", "each component needs std_dev", field="components")
    for key in item:
        if key not in _COMPONENT_KEYS:
            raise ToolError("InputError", f"unknown key in a component: {key}", field="components")
    name = item.get("name", f"component {index + 1}")
    if not isinstance(name, str):
        raise ToolError("InputError", "name must be a text", field="components")
    sens = _number("sensitivity", item.get("sensitivity", 1.0))
    std = _number("std_dev", item["std_dev"])
    unit = _parse(_text("unit", item["unit"]), "components") if "unit" in item else None
    if "sensitivity" in item and "unit" in item and "sensitivity_unit" not in item:
        raise ToolError(
            "InputError",
            f"component {name} has a sensitivity and a unit: sensitivity_unit is missing",
            field="components",
        )
    sens_unit = (
        _parse(_text("sensitivity_unit", item["sensitivity_unit"]), "components")
        if "sensitivity_unit" in item
        else None
    )
    dim_result = _exponents(result)
    if sens_unit is None:
        if unit is not None and _exponents(unit) != dim_result:
            raise _dimension_error(name, item["unit"], result_text, _exponents(unit))
        ratio = _ratio(unit, result)
        return {"name": name, "unit": unit, "c": sens, "u": std * ratio}
    product = tuple(a + b for a, b in zip(_exponents(unit), _exponents(sens_unit), strict=True))
    if product != dim_result:
        raise _dimension_error(name, item["unit"], result_text, product, item["sensitivity_unit"])
    c = sens * _factor(sens_unit)
    u = std * _factor(unit) / _factor(result)
    return {"name": name, "unit": unit, "c": c, "u": u}


def _ratio(unit: Any, result: Any) -> float:
    """Return the factor from unit to result; with no unit the value is already in the result unit."""
    if unit is None:
        return 1.0
    return _factor(unit) / _factor(result)


def _dimension_error(
    name: str, unit_text: str, result_text: str | None, dims: tuple[int, ...], sens_text: str | None = None
) -> ToolError:
    """Name the component whose unit has another dimension than the result unit."""
    what = unit_text + (f" times {sens_text}" if sens_text else "")
    return ToolError(
        "DimensionMismatchError",
        f"component {name} has {what}, which does not match the result unit {result_text}",
        field="components",
        unit=result_text,
    )


def _shares(c_list: list[float], u_list: list[float]) -> list[float]:
    """Return the variance share of each component (contribution_shares of gum)."""
    gum = load_library("gum")
    out = [0.0] * len(c_list)
    gum.contribution_shares(c_list, u_list, out)
    return out


def propagate_uncertainty(nominal: float, std_dev: float, function: str) -> dict[str, Any]:
    """Propagate a standard deviation through one of five fixed expressions."""
    value = _number("nominal", nominal)
    sd = _number("std_dev", std_dev)
    if sd < 0:
        raise ToolError(
            "LimitError",
            "std_dev must be at least 0",
            field="std_dev",
            limit={"name": "std_dev", "min": 0, "got": sd},
        )
    if function not in FUNCTIONS:
        raise ToolError("InputError", f"function must be one of: {', '.join(FUNCTIONS)}", field="function")
    lib = load_library("uncertain")
    try:
        x = lib.Uncertain(value, sd)
        result = {
            "x_times_x": lambda: x * x,
            "x_minus_x": lambda: x - x,
            "x_over_x": lambda: x / x,
            "cos_x": x.cos,
            "sqrt_x": x.sqrt,
        }[function]()
        return {"nominal": result.nominal, "std_dev": result.std_dev, "unit": None}
    except Exception as exc:
        raise ToolError(type(exc).__name__, f"{function} could not be computed", field="nominal") from exc
