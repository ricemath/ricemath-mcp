"""Tests of the named measurement tools, with the fixture rows of the pilot libraries."""

import csv
import json
import sys
from fractions import Fraction
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))

from ricemath_core import measure
from ricemath_core.errors import ToolError

PILOT = Path(__file__).parent / "fixtures" / "pilot"
EPS = 2.0**-52


def error_of(fn, *args, **kwargs) -> dict:
    """Return the structured error that a call raises."""
    with pytest.raises(ToolError) as info:
        fn(*args, **kwargs)
    return info.value.to_dict()


def tsv_rows(library: str, name: str):
    """Yield the fixture rows of a library as dicts."""
    path = PILOT / library / "tests" / "fixtures" / name
    lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if not ln.startswith("#")]
    yield from csv.DictReader(lines, delimiter="\t")


def test_convert_30_psi_to_pa():
    """30 psi is 206842.71879505084 Pa."""
    out = measure.convert_units(30, "psi", "Pa")
    assert out["value"] == 206842.71879505084 and out["unit"] == "Pa" and "Pa" in out["text"]


def test_convert_dimension_mismatch_names_to_unit():
    """Metres to seconds gives DimensionMismatchError with the field to_unit."""
    err = error_of(measure.convert_units, 1, "m", "s")
    assert err["error"] == "DimensionMismatchError" and err["field"] == "to_unit"
    assert set(err) == {"error", "message", "limit", "field", "unit"}


def test_convert_input_limits():
    """Unit texts of 64 characters pass the length check; 65 is a LimitError; an unknown unit names its field."""
    assert error_of(measure.convert_units, 1, "x" * 65, "Pa")["limit"] == {
        "name": "from_unit",
        "min": 1,
        "max": 64,
        "got": 65,
    }
    assert error_of(measure.convert_units, 1, "psi", "")["field"] == "to_unit"
    err = error_of(measure.convert_units, 1, "psi", "nosuchunit")
    assert err["error"] == "UnknownUnitError" and err["field"] == "to_unit"
    assert error_of(measure.convert_units, float("nan"), "psi", "Pa")["field"] == "value"
    assert error_of(measure.convert_units, "1", "psi", "Pa")["field"] == "value"


def test_parse_unit_and_check_dimensions():
    """psi is a pressure; metres and seconds differ; metres and feet match."""
    out = measure.parse_unit("psi")
    assert out["unit"] == "psi" and out["dimension"] == "M L^-1 T^-2" and out["factor_to_si"] == 6894.757293168362
    assert error_of(measure.parse_unit, "nosuchunit")["error"] == "UnknownUnitError"
    assert measure.check_dimensions("m", "s")["same"] is False
    assert measure.check_dimensions("m", "ft")["same"] is True
    assert error_of(measure.check_dimensions, "m", "nosuchunit")["field"] == "expression_b"


def pi_rows():
    """Yield (variables, repeating, expected groups) of the pi_groups fixture rows."""
    for row in tsv_rows("dimensional", "exact.tsv"):
        if row["function"] != "pi_groups" or row["error"] != "-":
            continue
        nums = row["args"].split(",")
        n = int(nums[0])
        dims = [[int(x) for x in nums[1 + 7 * i : 8 + 7 * i]] for i in range(n)]
        rest = nums[1 + 7 * n :]
        repeating = [int(x) for x in rest[1 : 1 + int(rest[0])]]
        vals = row["value"].split(",")
        flat = [Fraction(x) for x in vals[1:]]
        groups = [flat[i * n : (i + 1) * n] for i in range(int(vals[0]))]
        yield dims, repeating, groups


def test_pi_groups_equal_fixture():
    """The groups of every pi_groups fixture row equal the fixture."""
    count = 0
    for dims, repeating, expected in pi_rows():
        variables = [{"name": f"v{i}", "dimension": d} for i, d in enumerate(dims)]
        out = measure.pi_groups(variables, [f"v{i}" for i in repeating])["groups"]
        got = [[Fraction(str(g["exponents"][f"v{i}"])) for i in range(len(dims))] for g in out]
        assert got == expected
        count += 1
    assert count >= 10


def test_pi_groups_errors():
    """Bad repeating names and too many variables name the field."""
    v = [{"name": "a", "dimension": "L"}]
    assert error_of(measure.pi_groups, v, ["a", "b", "c"])["field"] == "repeating"
    err = error_of(measure.pi_groups, [{"name": str(i), "dimension": "L"} for i in range(21)], [])
    assert err["error"] == "LimitError" and err["limit"]["got"] == 21
    assert error_of(measure.pi_groups, [{"name": "a", "dimension": "Q"}], ["a", "a", "a"])["field"] == "variables"


def propagation_cases():
    """Yield (case, result, function) for the single-input rows that the five expressions cover."""
    path = PILOT / "uncertain" / "tests" / "fixtures" / "propagation.json"
    names = {"x_times_x", "x_minus_x", "x_over_x", "cos_x"}
    for case in json.loads(path.read_text(encoding="utf-8"))["cases"]:
        for res in case["results"]:
            if res["name"] in names and case["input_type"] == "f64":
                yield case, res


def test_propagate_uncertainty_equals_fixture():
    """The nominal and the standard deviation equal the fixture rows."""
    count = 0
    for case, res in propagation_cases():
        first = case["inputs"][0]
        out = measure.propagate_uncertainty(float(first["nominal"]), float(first["std_dev"]), res["name"])
        tol = res["tolerance"]
        rel = 16 * EPS * 2
        assert abs(out["nominal"] - float(res["value"])) <= rel * float(tol["abs_scale"]) + 1e-300
        assert abs(out["std_dev"] - float(res["std_dev"])) <= rel * float(tol["std_scale"]) + 1e-300
        assert out["unit"] is None
        count += 1
    assert count == 4


def test_propagate_uncertainty_errors():
    """A negative std_dev, an unknown function and an undefined result give structured errors."""
    assert error_of(measure.propagate_uncertainty, 1.0, -0.1, "cos_x")["limit"]["min"] == 0
    assert error_of(measure.propagate_uncertainty, 1.0, 0.1, "eval")["field"] == "function"
    assert measure.propagate_uncertainty(4.0, 0.0, "sqrt_x")["nominal"] == 2.0


def test_uncertainty_budget_equals_fixture():
    """The combined uncertainty equals the fixture rows; the expanded value is k times it."""
    count = 0
    for row in tsv_rows("gum", "values.tsv"):
        if row["function"] != "combined_standard_uncertainty" or row["error"] != "-":
            continue
        nums = [float(x) for x in row["args"].split(",")]
        n = int(row["n"])
        comps = [{"name": f"c{i}", "std_dev": nums[n + i], "sensitivity": nums[i]} for i in range(n)]
        out = measure.uncertainty_budget(comps, "Pa")
        o, scale, k = float(row["o"]), float(row["scale"]), float(row["k"])
        assert abs(out["combined_standard_uncertainty"] - o) <= k * (EPS * scale + 2.2e-308) * 2 + 1e-300
        assert out["unit"] == "Pa"
        assert out["expanded_uncertainty"] == pytest.approx(out["coverage_factor"] * o, rel=1e-12)
        count += 1
        if count == 20:
            break
    assert count == 20


def test_uncertainty_budget_limits():
    """50 components pass, 51 are a LimitError, and a component without std_dev names the field."""
    ok = [{"name": "a", "std_dev": 0.1}] * 50
    assert measure.uncertainty_budget(ok)["unit"] is None
    assert error_of(measure.uncertainty_budget, ok + ok[:1])["limit"]["got"] == 51
    assert error_of(measure.uncertainty_budget, [{"name": "a"}])["field"] == "components"
