"""The named measurement tools: units, dimensions and uncertainty. Each calls a pilot library."""

from __future__ import annotations

import math
from fractions import Fraction
from typing import Any

from . import units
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


def _parse(text: str, field: str) -> units.Parsed:
    """Parse a unit text; an error names the field."""
    return units.parse(text, field)


def _with_note(answer: dict[str, Any], notes: list[str]) -> dict[str, Any]:
    """Add the key note when a unit has a meaning that a reader must know."""
    return answer | {"note": " ".join(notes)} if notes else answer


def _dimension_text(exponents: Any) -> str:
    """Return the dimension of unit exponents as text, such as `M L^-1 T^-2`."""
    return load_library("dimensional").format_dimension(tuple(exponents), 64).strip()


def convert_units(value: float, from_unit: str, to_unit: str) -> dict[str, Any]:
    """Convert a number between two units: {value, unit, text}."""
    number = _number("value", value)
    src, dst = _text("from_unit", from_unit), _text("to_unit", to_unit)
    a, b = _parse(src, "from_unit"), _parse(dst, "to_unit")
    try:
        out, notes = units.convert(number, a, b, "to_unit")
    except ToolError:
        raise
    except Exception as exc:
        name = type(exc).__name__
        message = (
            f"cannot convert from {_dimension_text(a.exponents)} to {_dimension_text(b.exponents)}"
            if name == "DimensionMismatchError"
            else f"conversion failed: {name}"
        )
        raise ToolError(name, message, field="to_unit", unit=dst) from exc
    return _with_note({"value": out, "unit": dst, "text": f"{number} {src} = {out} {dst}"}, notes)


def _unit_name(unit: units.Parsed, text: str) -> str:
    """Return the symbol of a unit. A unit with no symbol of its own, such as kPa or mi/h, keeps the given text."""
    glue = load_library("units-glue")
    try:
        return glue.symbol_of(unit.unit)
    except glue.InvalidInputError:
        return text


def parse_unit(text: str) -> dict[str, Any]:
    """Parse a unit text: {unit, dimension, factor_to_si}; degC and degF also have offset_to_si.

    SI value = value * factor_to_si + offset_to_si.
    """
    unit = _parse(_text("text", text), "text")
    out = {
        "unit": _unit_name(unit, text),
        "dimension": _dimension_text(unit.exponents),
        "factor_to_si": _factor(unit),
    }
    if unit.affine:
        out["offset_to_si"] = load_library("units-glue").convert_text(0.0, unit.text, "K")
    return _with_note(out, unit.notes + ([units.RPM_ANGLE_NOTE] if unit.rpm else []))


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
    answer = {
        "combined_standard_uncertainty": combined,
        "coverage_factor": factor,
        "expanded_uncertainty": expanded,
        "unit": result_text,
        "components": out_rows,
    }
    return _with_note(answer, list(dict.fromkeys(note for row in rows for note in row["notes"])))


_COMPONENT_KEYS = ("name", "std_dev", "sensitivity", "unit", "sensitivity_unit")


def _exponents(parsed: units.Parsed | None) -> tuple[int, ...]:
    """Return the exponents of a parsed unit; no unit is dimensionless."""
    return (0,) * 7 if parsed is None else tuple(parsed.exponents)


def _factor(parsed: units.Parsed | None) -> float:
    """Return the factor of a unit to SI; an affine unit uses its scale only, never its offset."""
    if parsed is None:
        return 1.0
    if parsed.affine:
        return float(Fraction(parsed.unit.factor_num, parsed.unit.factor_den))
    return float(load_library("units-glue").factor_value(parsed.unit))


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
        ratio, notes = _ratio(unit, result)
        return {"name": name, "unit": unit, "c": sens, "u": std * ratio, "notes": notes}
    product = tuple(a + b for a, b in zip(_exponents(unit), _exponents(sens_unit), strict=True))
    if product != dim_result:
        raise _dimension_error(name, item["unit"], result_text, product, item["sensitivity_unit"])
    notes = _product_notes(unit, sens_unit, result)
    c = sens * _factor(sens_unit)
    u = std * _factor(unit) / _factor(result)
    return {"name": name, "unit": unit, "c": c, "u": u, "notes": notes}


def _ratio(unit: units.Parsed | None, result: units.Parsed | None) -> tuple[float, list[str]]:
    """Return the factor from unit to result, and notes; with no unit the value is already in the result unit."""
    if unit is None or result is None:
        return 1.0, []
    if unit.affine or result.affine:
        return _factor(unit) / _factor(result), unit.notes + result.notes
    first, second, notes = units.relate(unit, result, "components")
    factor = load_library("units-glue").factor_value
    return float(factor(first)) / float(factor(second)), notes


def _product_notes(unit: Any, sens_unit: units.Parsed, result: units.Parsed | None) -> list[str]:
    """Check the rpm of unit times sensitivity unit against the result, and return the notes."""
    parts = [part for part in (unit, sens_unit) if part is not None]
    left = units.Parsed(
        text="",
        unit=(result or sens_unit).unit,  # the caller has compared the dimensions
        symbols=tuple(s for part in parts for s in part.symbols) + ("*",),
        rpm=sum(part.rpm for part in parts),
        notes=[note for part in parts for note in part.notes],
    )
    right = result if result is not None else units.parse("1", "unit")
    return units.relate(left, right, "components")[2]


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


FORMULA_INPUTS_MAX = 30
NAME_MAX = 64
_INPUT_KEYS = ("name", "value", "std_dev")
_CORRELATION_KEYS = ("a", "b", "r")


def _limit_error(name: str, low: int, high: int, got: Any) -> ToolError:
    """Return the LimitError for a list that has too few or too many items."""
    return ToolError(
        "LimitError",
        f"{name} must have {low} to {high} items",
        field=name,
        limit={"name": name, "min": low, "max": high, "got": got},
    )


def _formula_inputs(inputs: Any) -> list[tuple[str, float, float]]:
    """Check the input list of uncertainty_propagate: (name, value, std_dev) rows."""
    if not isinstance(inputs, list) or not 1 <= len(inputs) <= FORMULA_INPUTS_MAX:
        raise _limit_error("inputs", 1, FORMULA_INPUTS_MAX, len(inputs) if isinstance(inputs, list) else None)
    rows: list[tuple[str, float, float]] = []
    for item in inputs:
        if not isinstance(item, dict) or set(item) != set(_INPUT_KEYS):
            raise ToolError("InputError", "each input needs exactly name, value and std_dev", field="inputs")
        name = item["name"]
        if not isinstance(name, str) or not name.isidentifier() or not name.isascii() or len(name) > NAME_MAX:
            raise ToolError("InputError", "an input name must be a short plain identifier", field="inputs")
        if name in rows_names(rows):
            raise ToolError("InputError", f"input name used twice: {name}", field="inputs")
        value = _number(f"inputs.{name}.value", item["value"])
        sd = _number(f"inputs.{name}.std_dev", item["std_dev"])
        if sd < 0:
            raise ToolError(
                "LimitError",
                f"std_dev of {name} must be at least 0",
                field="inputs",
                limit={"name": f"{name}.std_dev", "min": 0, "got": sd},
            )
        rows.append((name, value, sd))
    return rows


def rows_names(rows: list[tuple[str, float, float]]) -> list[str]:
    """Return the names of the input rows."""
    return [row[0] for row in rows]


def _correlation_pairs(correlations: Any, names: list[str]) -> dict[tuple[str, str], float]:
    """Check the correlation list; return r by sorted pair of names."""
    if correlations is None:
        return {}
    if not isinstance(correlations, list) or len(correlations) > FORMULA_INPUTS_MAX * FORMULA_INPUTS_MAX:
        raise ToolError("InputError", "correlations must be a list or null", field="correlations")
    pairs: dict[tuple[str, str], float] = {}
    for item in correlations:
        if not isinstance(item, dict) or set(item) != set(_CORRELATION_KEYS):
            raise ToolError("InputError", "each correlation needs exactly a, b and r", field="correlations")
        a, b = item["a"], item["b"]
        if a not in names or b not in names or a == b:
            raise ToolError("InputError", "a and b must be two different input names", field="correlations")
        r = _number("correlations.r", item["r"])
        if not -1.0 <= r <= 1.0:
            raise ToolError(
                "LimitError",
                "r must be from -1 to 1",
                field="correlations",
                limit={"name": "r", "min": -1, "max": 1, "got": r},
            )
        key = (a, b) if a < b else (b, a)
        if key in pairs:
            raise ToolError("InputError", f"correlation given twice for {a} and {b}", field="correlations")
        pairs[key] = r
    return pairs


def uncertainty_propagate(
    formula: str,
    inputs: list[dict[str, Any]],
    correlations: list[dict[str, Any]] | None = None,
    unit: str | None = None,
) -> dict[str, Any]:
    """Propagate uncertainty through a formula: {nominal, std_dev, unit, contributions}."""
    from .formula import evaluate, parse_formula

    rows = _formula_inputs(inputs)
    names = rows_names(rows)
    pairs = _correlation_pairs(correlations, names)
    unit_text = _text("unit", unit) if unit is not None else None
    tree = parse_formula(formula, names)
    lib = load_library("uncertain")
    live = [row for row in rows if row[2] > 0]
    try:
        values: dict[str, Any] = {name: lib.Uncertain(value, 0.0) for name, value, _ in rows}
        if live:
            cov = [
                [
                    a[2] * a[2] if a[0] == b[0] else pairs.get((min(a[0], b[0]), max(a[0], b[0])), 0.0) * a[2] * b[2]
                    for b in live
                ]
                for a in live
            ]
            try:
                made = lib.correlated_values([row[1] for row in live], cov)
            except lib.UncertainError as exc:
                raise ToolError(
                    type(exc).__name__, f"the correlations are not valid: {exc}", field="correlations"
                ) from exc
            for row, var in zip(live, made, strict=True):
                values[row[0]] = var
        result = evaluate(tree, values, lambda x: lib.Uncertain(x, 0.0))
        # The partial derivatives come from independent copies: derivative of a correlated value is mixed.
        alone = {name: lib.Uncertain(value, sd) for name, value, sd in rows}
        partial = evaluate(tree, alone, lambda x: lib.Uncertain(x, 0.0))
        contributions = []
        for name, _, sd in rows:
            sens = _sensitivity(partial, alone[name], sd > 0)
            contributions.append({"name": name, "sensitivity": sens, "contribution": sens * sd})
        nominal, spread = result.nominal, result.std_dev
    except ToolError:
        raise
    except (ArithmeticError, ValueError, TypeError, lib.UncertainError) as exc:
        raise ToolError(type(exc).__name__, f"the formula could not be computed: {exc}", field="formula") from exc
    return {"nominal": nominal, "std_dev": spread, "unit": unit_text, "contributions": contributions}


def _sensitivity(result: Any, var: Any, live: bool) -> float:
    """Return d result / d input; an input that the formula does not use has 0."""
    if not live:
        return 0.0
    try:
        return float(result.derivative(var))
    except load_library("uncertain").UncertainError:
        return 0.0


def dimensionless_number(symbol: str, inputs: dict[str, Any] | None = None) -> dict[str, Any]:
    """Compute a named dimensionless number, or describe it when there are no inputs."""
    dim = load_library("dimensional")
    text = _text("symbol", symbol)
    try:
        entry = dim.find(text)
    except Exception as exc:
        raise ToolError("InputError", f"unknown dimensionless number: {text}", field="symbol") from exc
    needs = [{"name": f.name, "dimension": _dimension_text(f.dimension), "exponent": f.exponent} for f in entry.factors]
    if not inputs:
        return {
            "name": entry.name,
            "symbol": entry.symbol,
            "definition": entry.definition,
            "inputs": needs,
        }
    if not isinstance(inputs, dict):
        raise ToolError("InputError", "inputs must be an object that maps names to values", field="inputs")
    wanted = [f.name for f in entry.factors]
    for key in inputs:
        if key not in wanted:
            raise ToolError("InputError", f"unknown input {key}; needs: {', '.join(wanted)}", field=f"inputs.{key}")
    missing = [n for n in wanted if n not in inputs]
    if missing:
        raise ToolError("InputError", f"missing input: {', '.join(missing)}", field=f"inputs.{missing[0]}")
    si = [_si_value(f, inputs[f.name]) for f in entry.factors]
    try:
        value = getattr(dim, entry.function)(*si)
    except Exception as exc:
        raise ToolError(type(exc).__name__, f"{entry.name} could not be computed", field="inputs") from exc
    return {"value": value, "unit": "1", "name": entry.name, "definition": entry.definition}


def _si_value(factor: Any, given: Any) -> float:
    """Return an input in SI units; a {value, unit} input is converted and its dimension is checked."""
    field = f"inputs.{factor.name}"
    if not isinstance(given, dict):
        return _number(field, given)
    if set(given) != {"value", "unit"}:
        raise ToolError("InputError", f"{factor.name} needs exactly value and unit", field=field)
    number = _number(field, given["value"])
    parsed = _parse(_text(field, given["unit"]), field)
    if parsed.rpm:
        raise ToolError(
            "AmbiguousUnitError",
            f"{factor.name} in rpm can mean turns or radians: give it in Hz or in rad/s, as the number needs",
            field=field,
        )
    if tuple(parsed.exponents) != tuple(factor.dimension):
        raise ToolError(
            "DimensionMismatchError",
            f"{factor.name} has unit {given['unit']} with dimension {_dimension_text(parsed.exponents)}; "
            f"it needs {_dimension_text(factor.dimension)}",
            field=field,
            unit=given["unit"],
        )
    return number * _factor(parsed)
