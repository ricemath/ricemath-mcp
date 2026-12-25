"""Steps of tests/features/cli.feature."""

import importlib
import json
import shlex
import sys
from pathlib import Path

import pytest
from pytest_bdd import given, parsers, scenarios, then, when  # pyright: ignore[reportMissingImports]

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))

from ricemath_core import cli, install  # pyright: ignore[reportMissingImports]

scenarios("features/cli.feature")


@pytest.fixture
def ctx() -> dict:
    """Hold the result of the When step."""
    return {}


@given(parsers.parse('the package "{package}" is not installed'))  # noqa: V103
def _missing(monkeypatch, package):
    """Step: block one import; new because no earlier step blocks a package."""
    real = importlib.import_module

    def fake(name, *args, **kwargs):
        if name == package:
            raise ImportError(name)
        return real(name, *args, **kwargs)

    monkeypatch.setattr(install.importlib, "import_module", fake)


@when(parsers.parse('the command runs "{line}"'))  # noqa: V103
def _run(ctx, capsys, line):
    """Step: run main; new because it is the only command step."""
    ctx["code"] = cli.main(shlex.split(line))
    ctx["out"] = capsys.readouterr().out


@then(parsers.parse("the exit code is {code:d}"))  # noqa: V103
def _code(ctx, code):
    """Step: exit code; new because it is the only exit-code step."""
    assert ctx["code"] == code


@then(parsers.parse('the output starts with "{text}"'))  # noqa: V103
def _starts(ctx, text):
    """Step: output start; new because it is the only output step."""
    assert ctx["out"].startswith(text)


@then("the output is one JSON object")  # noqa: V103
def _json(ctx):
    """Step: JSON output; new because it is the only JSON step."""
    assert isinstance(json.loads(ctx["out"]), dict) and len(ctx["out"].strip().splitlines()) == 1
