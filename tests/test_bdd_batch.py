"""Steps of tests/features/batch.feature."""

import csv
import io
import sys
from pathlib import Path

import pytest
from pytest_bdd import given, parsers, scenarios, then, when  # pyright: ignore[reportMissingImports]

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))

from ricemath_core import batch, calls, cli  # pyright: ignore[reportMissingImports]
from ricemath_core.errors import ToolError  # pyright: ignore[reportMissingImports]

scenarios("features/batch.feature")

GOOD = {"p": 0.95, "nu": 5.0}


@pytest.fixture
def ctx() -> dict:
    """Hold the rows, the answer or the error, and the exit code."""
    return {}


@given(parsers.parse("{n:d} rows of coverage_factor"))  # noqa: V103
def _rows(ctx, n):
    """Step: n good rows; new because it is the only step that makes many rows."""
    ctx["rows"] = [GOOD.copy() for _ in range(n)]
    ctx["lib"], ctx["fn"] = "gum", "coverage_factor"


@given("one bad row among good rows")  # noqa: V103
def _bad_row(ctx):
    """Step: good rows with one bad row in the middle; new because it is the only bad-row step."""
    ctx["rows"] = [GOOD.copy(), {"p": "x", "nu": 5.0}, GOOD.copy()]
    ctx["lib"], ctx["fn"] = "gum", "coverage_factor"


@given("the fixture rows of convert_text")  # noqa: V103
def _fixture(ctx):
    """Step: the convert_text rows of the units-glue fixtures; new because it is the only fixture step here."""
    path = Path(__file__).parent / "fixtures" / "pilot" / "units-glue" / "tests" / "fixtures" / "values.tsv"
    lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if not ln.startswith("#")]
    rows = []
    for row in csv.DictReader(lines, delimiter="\t"):
        if row["function"] == "convert_text" and row["error"] == "-":
            src, dst = row["units"].split(",")
            rows.append({"value": float(row["value"]), "from": src, "to": dst})
    ctx["rows"] = rows[:200]
    ctx["lib"], ctx["fn"] = "units-glue", "convert_text"


@given("a CSV file with one bad row")  # noqa: V103
def _csv_file(ctx, tmp_path):
    """Step: a CSV file with a bad row; new because it is the only file step."""
    path = tmp_path / "rows.csv"
    path.write_text("p,nu\n0.95,5\nbad,5\n0.99,5\n", encoding="utf-8")
    ctx["path"] = str(path)


@when("batch_call runs")  # noqa: V103
def _run_batch(ctx):
    """Step: run batch_call; keep the answer or the error."""
    try:
        ctx["answer"] = batch.batch_call(ctx["lib"], ctx["fn"], ctx["rows"])
    except ToolError as exc:
        ctx["error"] = exc


@when("ricemath batch runs")  # noqa: V103
def _run_cli(ctx, capsys):
    """Step: run the batch command on the CSV file; keep the exit code and the output."""
    ctx["code"] = cli.main(["batch", "gum.coverage_factor", "--csv", ctx["path"]])
    ctx["out"] = capsys.readouterr().out


@then(parsers.parse("the answer is a LimitError with got {n:d}"))  # noqa: V103
def _limit(ctx, n):
    """Step: the top-level LimitError with the count; new because it is the only limit step."""
    assert ctx["error"].error == "LimitError" and ctx["error"].limit["got"] == n


@then("only the bad row has an error")  # noqa: V103
def _only_bad(ctx):
    """Step: the second result is the only error; new because it is the only error-row step."""
    results = ctx["answer"]["results"]
    assert [("error" in r) for r in results] == [False, True, False]


@then("each result equals the result of call_function")  # noqa: V103
def _equal(ctx):
    """Step: compare each batch result with call_function; new because it is the only comparison step."""
    for row, result in zip(ctx["rows"], ctx["answer"]["results"]):
        assert result == calls.call_function("units-glue", "convert_text", row)


@then("all rows are written and the exit code is 1")  # noqa: V103
def _written(ctx):
    """Step: three lines of CSV and exit code 1; new because it is the only output step."""
    assert ctx["code"] == 1
    assert len(io.StringIO(ctx["out"]).readlines()) == 4
