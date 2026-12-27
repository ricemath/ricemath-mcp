"""Steps of tests/features/privacy_random_device.feature."""

import pytest
import test_privacy  # reuses allowed_file() of tests/test_privacy.py; new step only drives it
from pytest_bdd import given, parsers, scenarios, then, when  # pyright: ignore[reportMissingImports]

scenarios("features/privacy_random_device.feature")


@pytest.fixture
def ctx() -> dict:
    """Hold the path under test and the last answer of allowed_file()."""
    return {}


@given(parsers.parse('the path "{path}"'))  # noqa: V103
def _path(ctx, path):
    """Step: set the path; new because no existing step names a device path."""
    ctx["path"] = path


@when("allowed_file checks the path")  # noqa: RUF100  # vulture: decorator-registered step
def _check(ctx):
    """Step: call allowed_file(); new because the privacy check has no BDD step yet."""
    ctx["allowed"] = test_privacy.allowed_file(ctx["path"])


@then(parsers.parse("the check answers {answer}"))  # noqa: V103
def _answer(ctx, answer):
    """Step: compare the last answer; new because the scenario needs allowed and refused."""
    expected = {"allowed": True, "refused": False}[answer]
    assert ctx["allowed"] is expected, f"{ctx['path']} gave {ctx['allowed']}"
