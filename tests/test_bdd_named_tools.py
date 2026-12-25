"""Steps of tests/features/named_tools.feature."""

import sys
from pathlib import Path

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))

from ricemath_core import install, measure
from ricemath_core.errors import ToolError

scenarios("features/named_tools.feature")


@pytest.fixture
def ctx() -> dict:
    """Hold the result of the When step."""
    return {}


def run(ctx, fn, *args):
    """Run a tool body and keep the result or the error."""
    try:
        ctx["result"] = fn(*args)
    except ToolError as exc:
        ctx["error"] = exc


@given("the pilot libraries are installed")  # noqa: V103
def _installed():
    """Step: load each pilot package; new because no earlier step needs all four."""
    for library in install.PACKAGES:
        install.load_library(library)


@when(parsers.parse('convert_units runs with {value:g} from "{src}" to "{dst}"'))  # noqa: V103
def _convert(ctx, value, src, dst):
    """Step: convert; new because it is the only convert step."""
    run(ctx, measure.convert_units, value, src, dst)


@when(parsers.parse('check_dimensions runs for "{a}" and "{b}"'))  # noqa: V103
def _check(ctx, a, b):
    """Step: compare dimensions; new because it is the only dimension step."""
    run(ctx, measure.check_dimensions, a, b)


@when(parsers.parse('propagate_uncertainty runs with nominal {nominal:g} and std_dev {sd:g} for "{function}"'))  # noqa: V103
def _propagate(ctx, nominal, sd, function):
    """Step: propagate; new because it is the only propagation step."""
    run(ctx, measure.propagate_uncertainty, nominal, sd, function)


@then(parsers.parse('the value is {value:g} and the unit is "{unit}"'))  # noqa: V103
def _value_unit(ctx, value, unit):
    """Step: converted value; new because it is the only value-and-unit step."""
    assert ctx["result"]["value"] == pytest.approx(value, rel=1e-15) and ctx["result"]["unit"] == unit


@then(parsers.parse('the tool error is "{name}" with the field "{field}"'))  # noqa: V103
def _tool_error(ctx, name, field):
    """Step: error name and field; new because it is the only error-name step."""
    assert ctx["error"].error == name and ctx["error"].field == field


@then("the dimensions are not the same")  # noqa: V103
def _not_same(ctx):
    """Step: different dimensions; new because it is the only sameness step."""
    assert ctx["result"]["same"] is False


@then(parsers.parse("the nominal is {nominal:g} and the std_dev is {sd:g}"))  # noqa: V103
def _nominal_sd(ctx, nominal, sd):
    """Step: propagated pair; new because it is the only propagation result step."""
    assert ctx["result"]["nominal"] == pytest.approx(nominal) and ctx["result"]["std_dev"] == pytest.approx(sd)
