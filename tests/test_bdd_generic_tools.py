"""Steps of tests/features/generic_tools.feature."""

import sys
from pathlib import Path

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))

from ricemath_core import calls, catalog, install
from ricemath_core.errors import ToolError

scenarios("features/generic_tools.feature")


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


@given("the catalog of the pilot libraries")
def _catalog():  # noqa: V103
    """Step: the catalog loads from the repository; new because no earlier feature exists."""
    assert catalog.entries()


@given(parsers.parse('the package of the library "{library}" cannot be imported'))
def _blocked(monkeypatch, library):  # noqa: V103
    """Step: block one import; new because it is the only step that fakes a missing package."""
    package = install.PACKAGES[library]
    real = install.importlib.import_module

    def fake(name, *a, **k):
        if name == package:
            raise ImportError(name)
        return real(name, *a, **k)

    monkeypatch.setattr(install.importlib, "import_module", fake)


@when(parsers.parse('search_functions runs with query "{query}" and limit {limit:d}'))
def _search(ctx, query, limit):  # noqa: V103
    """Step: search; new because it is the only search step."""
    run(ctx, catalog.search_functions, query, limit)


@when(parsers.parse('describe_function runs for the unknown function "{function}" in "{library}"'))
def _describe(ctx, function, library):  # noqa: V103
    """Step: describe; new because it is the only describe step."""
    run(ctx, catalog.describe_function, library, function)


@when(parsers.parse("call_function runs with the value {value:g}"))
def _call_value(ctx, value):  # noqa: V103
    """Step: call with a number; new because it is the only call step with a number."""
    run(ctx, calls.call_function, "gum", "coverage_factor", {"p": value, "nu": 5.0})


@when(parsers.parse('call_function runs for "{library}"'))
def _call_lib(ctx, library):  # noqa: V103
    """Step: call a library; new because it is the only call step with a library."""
    run(ctx, calls.call_function, library, "coverage_factor", {"p": 0.95, "nu": 5.0})


@then(parsers.parse("it returns at most {n:d} rows"))
def _at_most(ctx, n):  # noqa: V103
    """Step: row count; new because it is the only count step."""
    assert len(ctx["result"]) <= n


@then(parsers.parse('the error names the field "{field}"'))
def _field(ctx, field):  # noqa: V103
    """Step: the field of the error; new because it is the only field step."""
    assert ctx["error"].field == field


@then("the error is LimitError with limit set")
def _limit(ctx):  # noqa: V103
    """Step: LimitError; new because it is the only limit step."""
    assert ctx["error"].error == "LimitError" and ctx["error"].limit


@then("NotInstalledError names the package and the install line")
def _not_installed(ctx):  # noqa: V103
    """Step: the missing package; new because it is the only install step."""
    err = ctx["error"]
    assert err.error == "NotInstalledError" and "pyrmathgum" in err.message and "pip install pyrmathgum" in err.message
