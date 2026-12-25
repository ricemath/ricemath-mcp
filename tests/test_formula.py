"""Tests of uncertainty_propagate, the formula reader and dimensionless_number."""

import ast
import math
import random
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python"))

from ricemath_core import measure  # pyright: ignore[reportMissingImports]
from ricemath_core.errors import ToolError  # pyright: ignore[reportMissingImports]


def inp(name: str, value: float, std_dev: float) -> dict:
    """Return one input row."""
    return {"name": name, "value": value, "std_dev": std_dev}


def run(formula: str, inputs: list, correlations: list | None = None) -> dict:
    """Run the tool."""
    return measure.uncertainty_propagate(formula, inputs, correlations)


XY = [inp("x", 2.0, 0.1), inp("y", 3.0, 0.2)]


def test_two_x_equals_x_plus_x():
    """2*x and x + x have the same std_dev."""
    x = [inp("x", 2.5, 0.3)]
    assert run("2*x", x)["std_dev"] == pytest.approx(run("x + x", x)["std_dev"], rel=1e-12)
    assert run("2*x", x)["std_dev"] == pytest.approx(0.6, rel=1e-12)


def test_x_minus_x_is_zero():
    """x - x has a std_dev of 0."""
    assert run("x - x", [inp("x", 2.5, 0.3)])["std_dev"] == 0.0


@pytest.mark.parametrize(
    ("r", "expected"),
    [
        (0.0, math.sqrt(3**2 * 0.1**2 + 2**2 * 0.2**2)),
        (1.0, 3 * 0.1 + 2 * 0.2),
        (-1.0, abs(3 * 0.1 - 2 * 0.2)),
    ],
)
def test_product_with_correlation(r, expected):
    """x*y with r of 0, 1 and -1 equals the exact first-order value."""
    out = run("x*y", XY, [{"a": "x", "b": "y", "r": r}])
    assert out["nominal"] == 6.0
    assert out["std_dev"] == pytest.approx(expected, rel=1e-12, abs=1e-15)


def test_contributions_are_partial_derivatives():
    """The sensitivities are the partial derivatives, also with a correlation."""
    out = run("x*y", XY, [{"a": "x", "b": "y", "r": 0.5}])
    got = {c["name"]: c for c in out["contributions"]}
    assert got["x"]["sensitivity"] == pytest.approx(3.0, rel=1e-12)
    assert got["y"]["sensitivity"] == pytest.approx(2.0, rel=1e-12)
    assert got["y"]["contribution"] == pytest.approx(0.4, rel=1e-12)


def test_exact_input_and_unit_label():
    """An input with std_dev 0 is exact and has no contribution."""
    out = measure.uncertainty_propagate("c*x", [inp("c", 5.0, 0.0), inp("x", 2.0, 0.1)], None, "m")
    assert out["std_dev"] == pytest.approx(0.5, rel=1e-12)
    assert out["unit"] == "m"
    assert out["contributions"][0]["contribution"] == 0.0


@pytest.mark.parametrize(
    ("formula", "old"),
    [
        ("x*x", "x_times_x"),
        ("x-x", "x_minus_x"),
        ("x/x", "x_over_x"),
        ("cos(x)", "cos_x"),
        ("sqrt(x)", "sqrt_x"),
    ],
)
def test_old_expressions_equal_old_tool(formula, old):
    """The five old expressions give the answers of propagate_uncertainty."""
    new = run(formula, [inp("x", 2.0, 0.1)])
    before = measure.propagate_uncertainty(2.0, 0.1, old)
    assert new["nominal"] == pytest.approx(before["nominal"], rel=1e-12, abs=1e-15)
    assert new["std_dev"] == pytest.approx(before["std_dev"], rel=1e-12, abs=1e-15)


REFUSED = [
    "x.real",
    "x[0]",
    "'a'",
    "z",
    "log(x)",
    "x < 2",
    "(lambda: 1)()",
    "sqrt(x=1)",
    "sqrt(x, x)",
    "sqrt()",
    "x ** (x + 1)",
    "x ** y ** x",
    "x // 2",
    "x % 2",
    "x if x else 1",
    "[x]",
    "{x: 1}",
    "x and x",
    "not x",
    "f'{x}'",
    "(y := x)",
    "x.sqrt()",
    "__import__('os')",
    "open('f')",
    "True",
    "None",
    "1j",
    "x +",
    "",
]


@pytest.mark.parametrize("formula", REFUSED)
def test_refused_forms(formula):
    """Every form outside the allowed list is an InputError with the field formula."""
    with pytest.raises(ToolError) as info:
        run(formula, [inp("x", 2.0, 0.1), inp("y", 3.0, 0.1)])
    assert info.value.field == "formula"
    assert info.value.error in ("InputError", "LimitError")


def test_refused_form_has_position():
    """The message of a refused form names the position."""
    with pytest.raises(ToolError) as info:
        run("x + z", XY)
    assert "position 5" in info.value.message


def test_size_limits():
    """A formula over 500 characters, 200 nodes or a depth of 40 is refused."""
    for text in ("x+" * 250 + "x", "+".join(["x"] * 101), "-" * 45 + "x"):
        with pytest.raises(ToolError) as info:
            run(text, XY)
        assert info.value.field == "formula"


def test_integer_exponent_and_constants():
    """An integer exponent works, and pi is a constant."""
    out = run("x**3 + pi", [inp("x", 2.0, 0.1)])
    assert out["nominal"] == pytest.approx(8.0 + math.pi, rel=1e-14)
    assert out["std_dev"] == pytest.approx(1.2, rel=1e-12)
    out = run("x ** y", [inp("x", 2.0, 0.0), inp("y", 3.0, 0.1)])
    assert out["std_dev"] == pytest.approx(8.0 * math.log(2.0) * 0.1, rel=1e-12)


def test_formula_source_has_no_eval():
    """formula.py has no call of eval, exec or compile."""
    source = (ROOT / "python" / "ricemath_core" / "formula.py").read_text(encoding="utf-8")
    calls = {n.func.id for n in ast.walk(ast.parse(source)) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
    assert not calls & {"eval", "exec", "compile", "__import__"}


def test_correlation_not_positive_semidefinite():
    """Three inputs with an impossible correlation give the library error with the field correlations."""
    three = [inp("a", 1.0, 1.0), inp("b", 1.0, 1.0), inp("c", 1.0, 1.0)]
    corr = [{"a": "a", "b": "b", "r": 1.0}, {"a": "b", "b": "c", "r": 1.0}, {"a": "a", "b": "c", "r": -1.0}]
    with pytest.raises(ToolError) as info:
        run("a+b+c", three, corr)
    assert info.value.field == "correlations"
    assert info.value.error == "NotPositiveSemidefiniteError"


def test_bad_inputs():
    """Wrong inputs and correlations name their field."""
    cases = [
        ("x", [], None, "inputs"),
        ("x", [inp("x", 1, 0.1), inp("x", 1, 0.1)], None, "inputs"),
        ("x", [inp("x", 1, -0.1)], None, "inputs"),
        ("x", [inp("x", 1, 0.1)], [{"a": "x", "b": "x", "r": 0.5}], "correlations"),
        ("x+y", XY, [{"a": "x", "b": "y", "r": 1.5}], "correlations"),
    ]
    for formula, inputs, corr, field in cases:
        with pytest.raises(ToolError) as info:
            run(formula, inputs, corr)
        assert info.value.field == field


def _generate(rng: random.Random, depth: int):
    """Return a formula text and the same function in Python, built from safe forms."""
    if depth == 0 or rng.random() < 0.2:
        name = rng.choice("xyz")
        return name, lambda v, name=name: v[name]
    a_text, a = _generate(rng, depth - 1)
    b_text, b = _generate(rng, depth - 1)
    kind = rng.choice(["+", "-", "*", "/", "sin", "cos", "exp", "sqrt", "pow", "atan"])
    if kind == "+":
        return f"({a_text} + {b_text})", lambda v: a(v) + b(v)
    if kind == "-":
        return f"({a_text} - {b_text})", lambda v: a(v) - b(v)
    if kind == "*":
        return f"({a_text} * {b_text})", lambda v: a(v) * b(v)
    if kind == "/":
        return f"({a_text} / (3 + sin({b_text})))", lambda v: a(v) / (3 + math.sin(b(v)))
    if kind == "pow":
        return f"({a_text} ** 2)", lambda v: a(v) ** 2
    if kind == "sqrt":
        return f"sqrt(1 + ({a_text}) * ({a_text}))", lambda v: math.sqrt(1 + a(v) * a(v))
    if kind == "exp":
        return f"exp(sin({a_text}))", lambda v: math.exp(math.sin(a(v)))
    fn = {"sin": math.sin, "cos": math.cos, "atan": math.atan}[kind]
    return f"{kind}({a_text})", lambda v: fn(a(v))


def test_property_against_central_differences():
    """For 200 generated formulas the std_dev equals the first-order value from central differences."""
    rng = random.Random(20261225)
    names = ["x", "y", "z"]
    values = {"x": 0.7, "y": -0.4, "z": 1.3}
    sds = {"x": 0.05, "y": 0.02, "z": 0.03}
    rxy = 0.6
    cov = {("x", "y"): rxy * sds["x"] * sds["y"]}
    rows = [inp(n, values[n], sds[n]) for n in names]
    for _ in range(200):
        text, fn = _generate(rng, 3)
        out = run(text, rows, [{"a": "x", "b": "y", "r": rxy}])
        grad = {}
        for n in names:
            h = 1e-5
            up, down = dict(values), dict(values)
            up[n] += h
            down[n] -= h
            grad[n] = (fn(up) - fn(down)) / (2 * h)
        var = sum(grad[n] ** 2 * sds[n] ** 2 for n in names) + 2 * grad["x"] * grad["y"] * cov[("x", "y")]
        expected = math.sqrt(max(var, 0.0))
        assert out["nominal"] == pytest.approx(fn(values), rel=1e-12, abs=1e-12), text
        assert out["std_dev"] == pytest.approx(expected, rel=1e-6, abs=1e-9), text


REYNOLDS = {
    "rho": {"value": 1, "unit": "g/cm^3"},
    "v": {"value": 1, "unit": "m/s"},
    "l": {"value": 10, "unit": "cm"},
    "mu": {"value": 1, "unit": "mPa*s"},
}


def test_reynolds_mixed_units():
    """Reynolds number of 1 g/cm^3, 1 m/s, 10 cm and 1 mPa s is 100000."""
    out = measure.dimensionless_number("Re", REYNOLDS)
    assert out["value"] == pytest.approx(100000.0, rel=1e-12)
    assert out["unit"] == "1"
    assert out["name"] == "Reynolds number"


def test_reynolds_plain_si_numbers():
    """An input may be a plain number in SI units."""
    out = measure.dimensionless_number("Re", {"rho": 1000.0, "v": 1.0, "l": 0.1, "mu": 0.001})
    assert out["value"] == pytest.approx(100000.0, rel=1e-12)


def test_dimensionless_without_inputs_describes():
    """With no inputs the answer has the definition and the needed inputs."""
    out = measure.dimensionless_number("Re")
    assert out["definition"] == "rho v l / mu"
    assert [i["name"] for i in out["inputs"]] == ["rho", "v", "l", "mu"]


def test_dimensionless_errors_name_the_input():
    """A wrong dimension, a missing or an unknown input names the field."""
    bad = REYNOLDS | {"v": {"value": 1, "unit": "kg"}}
    with pytest.raises(ToolError) as info:
        measure.dimensionless_number("Re", bad)
    assert info.value.field == "inputs.v"
    assert info.value.error == "DimensionMismatchError"
    with pytest.raises(ToolError) as info:
        measure.dimensionless_number("Re", {"rho": 1.0})
    assert info.value.field.startswith("inputs.")
    with pytest.raises(ToolError) as info:
        measure.dimensionless_number("Re", REYNOLDS | {"q": 1.0})
    assert info.value.field == "inputs.q"
    with pytest.raises(ToolError) as info:
        measure.dimensionless_number("NoSuchNumber")
    assert info.value.field == "symbol"
