"""Tests of the table tools: compute_from_table, table_uncertainty and convert_table_column. Files are made in tmp_path."""

import math
import sqlite3
import statistics
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python"))
sys.path.insert(0, str(ROOT / "tests"))

from make_sample_db import PIPE_ROWS, READINGS, make_sample_db
from ricemath_core import calls  # pyright: ignore[reportMissingImports]
from ricemath_core import sqlite_source as ss  # pyright: ignore[reportMissingImports]
from ricemath_core import table_compute as tc  # pyright: ignore[reportMissingImports]
from ricemath_core.errors import ToolError  # pyright: ignore[reportMissingImports]

REYNOLDS = {
    "rho": {"column": "density"},
    "v": {"column": "velocity"},
    "l": {"column": "diameter_mm", "unit": "mm", "to_unit": "m"},
    "mu": {"column": "viscosity"},
}


@pytest.fixture
def db(tmp_path):
    """Make sample.db and register it as source `s`."""
    path = make_sample_db(tmp_path)
    ss.configure({"s": str(path)})
    yield path
    ss.configure({})


def error_of(fn, *args, **kwargs) -> ToolError:
    """Run fn and return the ToolError it raises."""
    with pytest.raises(ToolError) as info:
        fn(*args, **kwargs)
    return info.value


def test_reynolds_equals_direct_calls(db):
    answer = tc.compute_from_table("s", "pipe", "dimensional", "reynolds", REYNOLDS, order_by=[{"column": "id"}])
    assert answer["table"] == "pipe" and answer["rows_used"] == 3 and answer["truncated"] is False
    for row, got in zip(PIPE_ROWS, answer["results"]):
        want = calls.call_function(
            "dimensional", "reynolds", {"rho": row[3], "v": row[2], "l": row[1] / 1000, "mu": row[4]}
        )["outputs"]["result"]["value"]
        assert got["value"] == pytest.approx(want, rel=1e-12)
        assert got["unit"] is None


def test_constant_value_input(db):
    inputs = {**REYNOLDS, "rho": {"value": 1000.0}}
    answer = tc.compute_from_table("s", "pipe", "dimensional", "reynolds", inputs, limit=1, order_by=[{"column": "id"}])
    assert answer["rows_used"] == 1 and answer["truncated"] is True
    want = calls.call_function("dimensional", "reynolds", {"rho": 1000.0, "v": 2.0, "l": 0.05, "mu": 0.001})
    assert answer["results"][0]["value"] == pytest.approx(want["outputs"]["result"]["value"], rel=1e-12)


def test_null_gives_error_for_that_row_only(db):
    con = sqlite3.connect(db)
    con.execute("UPDATE pipe SET velocity = NULL WHERE id = 2")
    con.commit()
    con.close()
    answer = tc.compute_from_table("s", "pipe", "dimensional", "reynolds", REYNOLDS, order_by=[{"column": "id"}])
    first, second, third = answer["results"]
    assert "value" in first and "value" in third
    assert second["error"] == "InputError" and second["field"] == "v" and "NULL" in second["message"]


def test_text_in_number_column(db):
    con = sqlite3.connect(db)
    con.execute("UPDATE pipe SET density = 'heavy' WHERE id = 1")
    con.commit()
    con.close()
    answer = tc.compute_from_table("s", "pipe", "dimensional", "reynolds", REYNOLDS, order_by=[{"column": "id"}])
    assert answer["results"][0]["error"] == "InputError" and answer["results"][0]["field"] == "rho"
    assert "value" in answer["results"][1]


def test_unknown_unit_is_one_error(db):
    inputs = {**REYNOLDS, "l": {"column": "diameter_mm", "unit": "mm", "to_unit": "florp"}}
    err = error_of(tc.compute_from_table, "s", "pipe", "dimensional", "reynolds", inputs)
    assert err.field == "l"


def test_dimension_mismatch_is_one_error(db):
    inputs = {**REYNOLDS, "l": {"column": "diameter_mm", "unit": "mm", "to_unit": "s"}}
    assert error_of(tc.compute_from_table, "s", "pipe", "dimensional", "reynolds", inputs).field == "l"


def test_no_rows(db):
    where = [{"column": "id", "op": ">", "value": 99}]
    err = error_of(tc.compute_from_table, "s", "pipe", "dimensional", "reynolds", REYNOLDS, where)
    assert err.error == "InputError" and err.field == "where"


@pytest.mark.parametrize(
    "inputs",
    [{}, {"rho": 1}, {"rho": {"value": "x"}}, {"rho": {"column": "id", "unit": "mm"}}, {"rho": {"value": 1}}],
)
def test_bad_inputs(db, inputs):
    assert error_of(tc.compute_from_table, "s", "pipe", "dimensional", "reynolds", inputs).error == "InputError"


def test_unknown_column_and_function(db):
    bad = {**REYNOLDS, "mu": {"column": "nope"}}
    assert error_of(tc.compute_from_table, "s", "pipe", "dimensional", "reynolds", bad).field == "columns"
    assert error_of(tc.compute_from_table, "s", "pipe", "dimensional", "nope", REYNOLDS).field == "function"


def test_uncertainty_equals_hand_calculation(db):
    answer = tc.table_uncertainty("s", "thermometer", "reading", unit="degC")
    values = [v for v in READINGS if v is not None]
    mean = statistics.fmean(values)
    u = statistics.stdev(values) / math.sqrt(len(values))
    assert answer["table"] == "thermometer" and answer["truncated"] is False
    assert answer["count"] == 5 and answer["null_left_out"] == 2 and answer["rows_used"] == 7
    assert answer["unit"] == "degC"
    assert answer["mean"] == pytest.approx(mean, rel=1e-12)
    assert answer["std_uncertainty_of_mean"] == pytest.approx(u, rel=1e-12)
    assert answer["degrees_of_freedom"] == 4
    want = calls.call_function("gum", "expanded_uncertainty", {"u_c": u, "p": 0.95, "nu": 4.0})
    assert answer["expanded_uncertainty"] == pytest.approx(want["outputs"]["result"]["value"], rel=1e-12)


def test_uncertainty_unit_null_and_where(db):
    where = [{"column": "id", "op": "<=", "value": 4}]
    answer = tc.table_uncertainty("s", "thermometer", "reading", where)
    assert answer["unit"] is None and answer["count"] == 3 and answer["null_left_out"] == 1


def test_uncertainty_needs_two_values(db):
    where = [{"column": "id", "op": "<=", "value": 1}]
    assert error_of(tc.table_uncertainty, "s", "thermometer", "reading", where).field == "column"
    where = [{"column": "id", "op": "=", "value": 3}]
    assert error_of(tc.table_uncertainty, "s", "thermometer", "reading", where).field == "column"


def test_uncertainty_text_in_column(db):
    con = sqlite3.connect(db)
    con.execute("UPDATE thermometer SET reading = 'hot' WHERE id = 1")
    con.commit()
    con.close()
    assert error_of(tc.table_uncertainty, "s", "thermometer", "reading").error == "InputError"


def test_uncertainty_over_the_limit_is_a_limit_error(db):
    con = sqlite3.connect(db)
    con.executemany("INSERT INTO thermometer VALUES (?,?)", [(i, 20.0 + i % 7) for i in range(100, 100 + 100000)])
    con.commit()
    con.close()
    err = error_of(tc.table_uncertainty, "s", "thermometer", "reading")
    assert err.error == "LimitError" and err.limit == {"name": "rows", "max": 100000, "got": 100001}


def test_convert_column(db):
    answer = tc.convert_table_column("s", "pipe", "diameter_mm", "mm", "m")
    assert [r["value"] for r in answer["results"]] == pytest.approx([r[1] / 1000 for r in PIPE_ROWS], rel=1e-12)
    assert answer["table"] == "pipe" and answer["rows_used"] == 3 and answer["truncated"] is False
    assert answer["results"][0]["unit"] == "m"


def test_convert_column_limit_and_null(db):
    answer = tc.convert_table_column("s", "thermometer", "reading", "mm", "m", None, 3)
    assert answer["truncated"] is True and answer["rows_used"] == 3
    assert answer["results"][2]["error"] == "InputError" and "NULL" in answer["results"][2]["message"]
    assert answer["results"][0]["value"] == pytest.approx(0.0201, rel=1e-12)


def test_convert_column_unknown_unit_and_mismatch(db):
    assert error_of(tc.convert_table_column, "s", "pipe", "diameter_mm", "mm", "florp").field in (
        "to_unit",
        "from_unit",
    )
    assert error_of(tc.convert_table_column, "s", "pipe", "diameter_mm", "mm", "s").field == "to_unit"


def test_docs_example_matches_answers(db):
    import json
    import re

    text = (ROOT / "docs" / "data-sources.md").read_text(encoding="utf-8")
    first, second = (json.loads(b) for b in re.findall(r"```json\n(.*?)\n```", text, re.DOTALL))
    got = tc.compute_from_table("s", "pipe", "dimensional", "reynolds", REYNOLDS, None, [{"column": "id"}])
    assert [r["value"] for r in got["results"]] == pytest.approx([r["value"] for r in first["results"]], rel=1e-9)
    assert {k: got[k] for k in ("table", "rows_used", "truncated")} == {
        k: first[k] for k in ("table", "rows_used", "truncated")
    }
    stat = tc.table_uncertainty("s", "thermometer", "reading", None, "degC")
    assert stat.keys() == second.keys()
    for key, want in second.items():
        assert stat[key] == pytest.approx(want, rel=1e-5) if isinstance(want, float) else stat[key] == want
