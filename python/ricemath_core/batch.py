"""Call one function for many rows: batch_call, and the CSV form that the command `ricemath batch` uses."""

from __future__ import annotations

import csv
import io
import time
from typing import Any

from . import call_limits, calls, catalog, withdrawn
from .errors import ToolError

BUDGET_MARGIN = 3.0

ROWS_MIN = 1
ROWS_MAX = 1000
NUMBERS_MAX = 100000


def budget_seconds() -> float:
    """Return the time budget of a hosted bulk call: the call limit less 3 seconds, at least 0.5."""
    from .hosted_workers import call_seconds

    return max(call_seconds() - BUDGET_MARGIN, 0.5)


def parse_value(text: str) -> Any:
    """Read one CSV cell: an int, a float, or else the text as it is."""
    try:
        return int(text)
    except ValueError:
        try:
            return float(text)
        except ValueError:
            return text


def _check_rows(rows: Any) -> int:
    """Check the count of rows and return it. A count outside 1 to 1000 is a LimitError."""
    if not isinstance(rows, list):
        raise ToolError("InputError", "rows must be a list of objects", field="rows")
    count = len(rows)
    if not ROWS_MIN <= count <= ROWS_MAX:
        raise ToolError(
            "LimitError",
            f"rows must have from {ROWS_MIN} to {ROWS_MAX} items",
            field="rows",
            limit={"name": "rows", "min": ROWS_MIN, "max": ROWS_MAX, "got": count},
        )
    return count


def _check_shared(shared: Any, rows: list[Any]) -> dict[str, Any]:
    """Check the shared inputs. A name in shared and in a row is an InputError."""
    if shared is None:
        return {}
    if not isinstance(shared, dict):
        raise ToolError("InputError", "shared must be an object", field="shared")
    for row in rows:
        if isinstance(row, dict):
            for key in row:
                if key in shared:
                    raise ToolError("InputError", f"{key} is in both shared and the row", field=str(key)[:100])
    return shared


def _check_numbers(rows: list[Any], shared: dict[str, Any]) -> None:
    """Count the numbers of all rows together. More than 100000 is a LimitError."""
    total = sum(calls.count_numbers(value) for value in shared.values()) * len(rows)
    total += sum(calls.count_numbers(row) for row in rows if isinstance(row, dict))
    if total > NUMBERS_MAX:
        raise ToolError(
            "LimitError",
            f"more than {NUMBERS_MAX} numbers in all rows together",
            field="rows",
            limit={"name": "numbers", "max": NUMBERS_MAX, "got": total},
        )


def batch_call(
    library: str,
    function: str,
    rows: list[Any],
    variant: str | None = None,
    shared: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Call a function once for each row. Return one result or one structured error per row, in order."""
    _check_rows(rows)
    catalog.find_function(library, function)
    if variant not in (None, "f64", "f32"):
        raise ToolError("InputError", f"unknown variant {variant}", field="variant")
    common = _check_shared(shared, rows)
    _check_numbers(rows, common)
    results: list[dict[str, Any]] = []
    hosted = withdrawn.is_hosted()
    deadline = time.monotonic() + budget_seconds() if hosted else None
    for row in rows:
        if deadline is not None and results and time.monotonic() >= deadline:
            break
        try:
            if not isinstance(row, dict):
                raise ToolError("InputError", "each row must be an object of inputs", field="rows")
            if hosted:
                call_limits.check(library, function, {**common, **row})
            results.append(calls.call_function(library, function, {**common, **row}, variant))
        except ToolError as exc:
            results.append(exc.to_dict())
    done = len(results)
    failed = sum(1 for result in results if "error" in result)
    answer: dict[str, Any] = {"library": library, "function": function, "variant": variant or "f64", "results": results}
    answer.update({"good": done - failed, "failed": failed, "complete": done == len(rows), "done": done})
    if done < len(rows):
        answer["next_row"] = done
    return answer


def read_csv(path: str) -> tuple[list[str], list[dict[str, Any]]]:
    """Read a CSV file with the input names in its first line. Return the names and the rows."""
    try:
        with open(path, newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            columns = list(reader.fieldnames or [])
            rows = [
                {key: parse_value(value) for key, value in raw.items() if key is not None and value not in (None, "")}
                for raw in reader
            ]
    except (OSError, UnicodeDecodeError, csv.Error) as exc:
        raise ToolError("InputError", "the CSV file cannot be read", field="csv") from exc
    if not columns:
        raise ToolError("InputError", "the CSV file has no header line", field="csv")
    return columns, rows


def csv_text(columns: list[str], input_rows: list[dict[str, Any]], answer: dict[str, Any]) -> str:
    """Return CSV text with the input columns, the result, its unit and the error of each row."""
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow([*columns, "result", "result_unit", "error"])
    for row, result in zip(input_rows, answer["results"]):
        cells = [row.get(column, "") for column in columns]
        if "error" in result:
            writer.writerow([*cells, "", "", f"{result['error']}: {result['message']}"])
        else:
            outcome = result["outputs"]["result"]
            writer.writerow([*cells, outcome["value"], outcome["unit"] or "", ""])
    return out.getvalue()


def has_error(answer: dict[str, Any]) -> bool:
    """Say whether one row of the answer has an error."""
    return any("error" in result for result in answer["results"])
