"""Tests of batch_call and of the CSV form of the command ricemath batch."""

import csv
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))

from ricemath_core import batch, calls, cli  # pyright: ignore[reportMissingImports]
from test_tools_generic import error_of  # pyright: ignore[reportMissingImports]

PILOT = Path(__file__).parent / "fixtures" / "pilot"
GOOD = {"p": 0.95, "nu": 5.0}


def test_1000_rows_are_accepted():
    """1000 good rows give 1000 results, all without an error."""
    answer = batch.batch_call("gum", "coverage_factor", [GOOD] * 1000)
    assert len(answer["results"]) == 1000
    assert all("outputs" in r for r in answer["results"])


def test_1001_rows_give_limit_error():
    """1001 rows are a LimitError with the limit and the count got."""
    err = error_of(batch.batch_call, "gum", "coverage_factor", [GOOD] * 1001)
    assert err["error"] == "LimitError" and err["field"] == "rows"
    assert err["limit"] == {"name": "rows", "min": 1, "max": 1000, "got": 1001}


def test_zero_rows_give_limit_error():
    """An empty list is a LimitError with got 0."""
    assert error_of(batch.batch_call, "gum", "coverage_factor", [])["limit"]["got"] == 0


def test_one_bad_row_does_not_stop_the_others():
    """Only the bad row has an error; the rows before and after it have results."""
    answer = batch.batch_call("gum", "coverage_factor", [GOOD, {"p": "x", "nu": 5.0}, GOOD])
    assert "outputs" in answer["results"][0] and "outputs" in answer["results"][2]
    assert answer["results"][1]["error"] == "InputError"
    assert answer["results"][1]["field"] == "p"


def test_row_that_is_not_an_object_is_an_error_row():
    """A row that is a number is an InputError for that row only."""
    answer = batch.batch_call("gum", "coverage_factor", [GOOD, 3])
    assert answer["results"][1]["error"] == "InputError"
    assert "outputs" in answer["results"][0]


def test_shared_inputs_fill_the_rows():
    """A shared input is used for each row."""
    answer = batch.batch_call("gum", "coverage_factor", [{"p": 0.95}, {"p": 0.99}], shared={"nu": 5.0})
    assert answer["results"][0] == calls.call_function("gum", "coverage_factor", {"p": 0.95, "nu": 5.0})


def test_name_in_shared_and_row_is_input_error():
    """A name in both shared and a row is an InputError that names the field."""
    err = error_of(batch.batch_call, "gum", "coverage_factor", [GOOD], shared={"nu": 5.0})
    assert err["error"] == "InputError" and err["field"] == "nu"


def test_numbers_in_all_rows_are_limited():
    """More than 100000 numbers in all rows together is a LimitError."""
    err = error_of(batch.batch_call, "gum", "coverage_factor", [GOOD], shared={"junk": [0] * 100001})
    assert err["error"] == "LimitError" and err["limit"]["max"] == 100000


def test_unknown_function_names_the_field():
    """An unknown library or function is an error that names its field."""
    assert error_of(batch.batch_call, "gum", "nope", [GOOD])["field"] == "function"
    assert error_of(batch.batch_call, "nolib", "x", [GOOD])["field"] == "library"


def fixture_rows() -> list[dict]:
    """Return the convert_text rows of the units-glue pilot fixtures as inputs."""
    lines = (PILOT / "units-glue" / "tests" / "fixtures" / "values.tsv").read_text(encoding="utf-8").splitlines()
    out = []
    for row in csv.DictReader([ln for ln in lines if not ln.startswith("#")], delimiter="\t"):
        if row["function"] == "convert_text" and row["error"] == "-":
            src, dst = row["units"].split(",")
            out.append({"value": float(row["value"]), "from": src, "to": dst})
    return out[:200]


def test_fixture_rows_equal_call_function():
    """Each result of batch_call equals the result of call_function for the same row."""
    rows = fixture_rows()
    assert len(rows) >= 10
    answer = batch.batch_call("units-glue", "convert_text", rows)
    for row, result in zip(rows, answer["results"]):
        assert result == calls.call_function("units-glue", "convert_text", row)


def test_csv_quotes_and_commas_survive(tmp_path):
    """A text with a comma and a quote is written as one CSV cell and reads back unchanged."""
    text = 'm, "x"'
    answer = {"results": [{"error": "InputError", "message": "bad", "field": "from"}]}
    line = batch.csv_text(["from"], [{"from": text}], answer)
    assert list(csv.reader(io.StringIO(line)))[1][0] == text


def test_cli_writes_all_rows_and_exit_one_for_bad_row(tmp_path, capsys):
    """A CSV file with one bad row: every row is written and the exit code is 1."""
    path = tmp_path / "rows.csv"
    path.write_text("p,nu\n0.95,5\nbad,5\n0.99,5\n", encoding="utf-8")
    code = cli.main(["batch", "gum.coverage_factor", "--csv", str(path)])
    lines = capsys.readouterr().out.splitlines()
    assert code == 1
    assert len(lines) == 4 and lines[0].startswith("p,nu,result,result_unit,error")
    assert "InputError" in lines[2] and lines[1].startswith("0.95,5,")


def test_cli_good_file_exit_zero(tmp_path, capsys):
    """A CSV file with good rows gives exit code 0."""
    path = tmp_path / "rows.csv"
    path.write_text("p\n0.95\n0.99\n", encoding="utf-8")
    assert cli.main(["batch", "gum.coverage_factor", "--csv", str(path), "nu=5"]) == 0
    assert len(capsys.readouterr().out.splitlines()) == 3


def test_counts_in_local_mode():
    """Given one good row of three, then good is 1, failed is 2, complete is true; results keep their form."""
    answer = batch.batch_call("gum", "coverage_factor", [GOOD, {"p": "x"}, {}])
    assert (answer["good"], answer["failed"], answer["complete"], answer["done"]) == (1, 2, True, 3)
    assert "next_row" not in answer and len(answer["results"]) == 3


def test_hosted_budget_gives_partial_answer_and_continuation(monkeypatch):
    """Given rows that need more time than the budget, then complete is false and next_row continues them."""
    from ricemath_core import withdrawn  # pyright: ignore[reportMissingImports]

    whole = batch.batch_call("gum", "coverage_factor", [GOOD] * 6)
    monkeypatch.setattr(withdrawn, "is_hosted", lambda: True)
    monkeypatch.setattr(batch, "budget_seconds", lambda: -1.0)
    first = batch.batch_call("gum", "coverage_factor", [GOOD] * 6)
    assert first["complete"] is False and first["done"] == 1 and first["next_row"] == 1
    results = list(first["results"])
    rows = [GOOD] * 6
    while True:
        part = batch.batch_call("gum", "coverage_factor", rows[len(results) :])
        results += part["results"]
        if part["complete"]:
            break
    assert results == whole["results"]
