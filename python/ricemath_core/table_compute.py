"""Compute from the rows of a SQLite table. The server reads the rows and calls the library; no number goes through the model."""

from __future__ import annotations

import math
from typing import Any

from . import batch, calls, catalog, measure, sqlite_source
from .errors import ToolError

STAT_ROWS_MAX = 100000
MIN_VALUES = 2
PROBABILITY = 0.95


def _bad(message: str, field: str | None = None) -> ToolError:
    """Return an InputError."""
    return ToolError("InputError", message, field=field)


def _number(value: Any, column: str, field: str) -> float:
    """Return a cell as a finite float. NULL, a text and a flag are errors."""
    if value is None:
        raise _bad(f"NULL in column {column}", field)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise _bad(f"column {column} has a value that is not a number", field)
    number = float(value)
    if not math.isfinite(number):
        raise _bad(f"column {column} has a value that is not finite", field)
    return number


def _convert(number: float, spec: dict[str, Any], field: str) -> float:
    """Convert a number with units-glue when the spec has unit and to_unit."""
    unit, target = spec.get("unit"), spec.get("to_unit")
    if unit is target is None:
        return number
    if unit is None or target is None:
        raise _bad("unit and to_unit go together", field)
    try:
        return float(measure.convert_units(number, unit, target)["value"])
    except ToolError as exc:
        raise ToolError(exc.error, exc.message, field=field, limit=exc.limit, unit=exc.unit) from None


def _check_unit_specs(inputs: dict[str, Any]) -> list[str]:
    """Check the units of all specs once, so that an unknown unit is one error and not one per row. Return the notes."""
    notes = []
    for name, spec in inputs.items():
        if "column" in spec and (spec.get("unit") is not None or spec.get("to_unit") is not None):
            _convert(1.0, spec, name)
            notes.append(measure.convert_units(1.0, spec["unit"], spec["to_unit"]).get("note"))
    return list(dict.fromkeys(note for note in notes if note))


def _check_inputs(inputs: Any) -> dict[str, dict[str, Any]]:
    """Check that each input maps to {column} or {value} with optional unit and to_unit."""
    if not isinstance(inputs, dict) or not inputs:
        raise _bad("inputs maps each input name to {column} or {value}", "inputs")
    for name, spec in inputs.items():
        if not isinstance(spec, dict):
            raise _bad(f"input {name} must be an object", str(name)[:100])
        keys = set(spec)
        if keys == {"value"}:
            if isinstance(spec["value"], bool) or not isinstance(spec["value"], (int, float)):
                raise _bad(f"input {name} value must be a number", str(name)[:100])
        elif not ("column" in keys and keys <= {"column", "unit", "to_unit"} and isinstance(spec["column"], str)):
            raise _bad(f"input {name} is {{column}}, {{value}} or {{column, unit, to_unit}}", str(name)[:100])
    return inputs


def _answer(table: str, rows_used: int, truncated: bool) -> dict[str, Any]:
    """Start an answer with the parts that every tool names."""
    return {"table": table, "rows_used": rows_used, "truncated": truncated}


def compute_from_table(
    source: str,
    table: str,
    library: str,
    function: str,
    inputs: dict[str, Any],
    where: list[dict[str, Any]] | None = None,
    order_by: list[dict[str, Any]] | None = None,
    limit: int = sqlite_source.DEFAULT_LIMIT,
) -> dict[str, Any]:
    """Call a library function for each row. A bad row has an error and the other rows still have results."""
    specs = _check_inputs(inputs)
    notes = _check_unit_specs(specs)
    needed = sorted({s["column"] for s in specs.values() if "column" in s})
    if not needed:
        raise _bad("at least one input must come from a column", "inputs")
    read = sqlite_source.read_rows(source, table, needed, where, order_by, limit)
    rows = read["rows"]
    if not rows:
        raise _bad("no rows match", "where")
    index = {c: i for i, c in enumerate(read["columns"])}
    good: list[dict[str, Any]] = []
    where_row: list[int] = []
    results: list[dict[str, Any] | None] = [None] * len(rows)
    for n, row in enumerate(rows):
        try:
            args: dict[str, Any] = {}
            for name, spec in specs.items():
                if "value" in spec:
                    args[name] = spec["value"]
                else:
                    number = _number(row[index[spec["column"]]], spec["column"], name)
                    args[name] = _convert(number, spec, name)
            good.append(args)
            where_row.append(n)
        except ToolError as exc:
            results[n] = {"row": n, **exc.to_dict()}
    if good:
        done = batch.batch_call(library, function, good)
        for n, outcome in zip(where_row, done["results"]):
            if "error" in outcome:
                results[n] = {"row": n, **outcome}
            else:
                result = outcome["outputs"]["result"]
                results[n] = {"row": n, **result}
    else:
        catalog.find_function(library, function)
    return _answer(table, len(rows), read["truncated"]) | {
        "library": library,
        "function": function,
        "results": results,
        **({"note": " ".join(notes)} if notes else {}),
    }


def table_uncertainty(
    source: str,
    table: str,
    column: str,
    where: list[dict[str, Any]] | None = None,
    unit: str | None = None,
) -> dict[str, Any]:
    """Give the mean, the standard uncertainty of the mean and the 95 % expanded uncertainty of repeated readings."""
    if unit is not None and not isinstance(unit, str):
        raise _bad("unit must be a text or null", "unit")
    read = sqlite_source.read_rows(source, table, [column], where, None, STAT_ROWS_MAX, STAT_ROWS_MAX)
    if read["truncated"]:
        raise ToolError(
            "LimitError",
            f"the table has more than {STAT_ROWS_MAX} rows for this query; a statistic of a part of the rows is wrong",
            field="where",
            limit={"name": "rows", "max": STAT_ROWS_MAX, "got": STAT_ROWS_MAX + 1},
        )
    values = [r[0] for r in read["rows"] if r[0] is not None]
    left_out = len(read["rows"]) - len(values)
    numbers = [_number(v, column, "column") for v in values]
    if len(numbers) < MIN_VALUES:
        raise _bad(f"at least {MIN_VALUES} values that are not NULL are needed; got {len(numbers)}", "column")
    type_a = calls.call_function("gum", "type_a_evaluation", {"values": numbers})["outputs"]["result"]["value"]
    mean, s, u, dof = type_a
    expanded = calls.call_function("gum", "expanded_uncertainty", {"u_c": u, "p": PROBABILITY, "nu": dof})
    big_u = expanded["outputs"]["result"]["value"]
    return _answer(table, len(read["rows"]), False) | {
        "column": column,
        "unit": unit,
        "count": len(numbers),
        "null_left_out": left_out,
        "mean": mean,
        "std_dev": s,
        "std_uncertainty_of_mean": u,
        "degrees_of_freedom": dof,
        "coverage_probability": PROBABILITY,
        "expanded_uncertainty": big_u,
    }


def convert_table_column(
    source: str,
    table: str,
    column: str,
    from_unit: str,
    to_unit: str,
    where: list[dict[str, Any]] | None = None,
    limit: int = sqlite_source.DEFAULT_LIMIT,
) -> dict[str, Any]:
    """Convert a column from one unit to another with units-glue. A bad cell has an error for its row only."""
    trial = measure.convert_units(1.0, from_unit, to_unit)  # an unknown unit or a dimension mismatch is one error
    read = sqlite_source.read_rows(source, table, [column], where, None, limit)
    spec = {"unit": from_unit, "to_unit": to_unit}
    values: list[dict[str, Any]] = []
    for n, row in enumerate(read["rows"]):
        try:
            number = _number(row[0], column, "column")
            values.append({"row": n, "value": _convert(number, spec, "column"), "unit": to_unit})
        except ToolError as exc:
            values.append({"row": n, **exc.to_dict()})
    return _answer(table, len(read["rows"]), read["truncated"]) | {
        "column": column,
        "from_unit": from_unit,
        "to_unit": to_unit,
        "results": values,
        **({"note": trial["note"]} if "note" in trial else {}),
    }
