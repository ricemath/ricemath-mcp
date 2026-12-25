"""Tests of the command ricemath."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))

from ricemath_core import cli


def run(capsys, *argv):
    """Run the command; return the exit code and stdout."""
    code = cli.main(list(argv))
    return code, capsys.readouterr().out


def test_convert_text(capsys):
    """convert prints the value and unit."""
    assert run(capsys, "convert", "30", "psi", "Pa") == (0, "206842.71879505084 Pa\n")


def test_convert_json(capsys):
    """--json prints one object."""
    code, out = run(capsys, "convert", "30", "psi", "Pa", "--json")
    assert code == 0 and json.loads(out)["unit"] == "Pa"


def test_mismatch_json(capsys):
    """A mismatch gives exit 1 and the error object."""
    code, out = run(capsys, "convert", "1", "m", "s", "--json")
    assert code == 1 and json.loads(out)["error"] == "DimensionMismatchError"


def test_usage_errors(capsys):
    """Unknown subcommand and missing argument give exit 2."""
    assert run(capsys, "nope")[0] == 2
    assert run(capsys, "convert", "1", "m")[0] == 2
    assert run(capsys, "describe")[0] == 2


def test_list_search_describe_call(capsys):
    """The catalog subcommands work."""
    code, out = run(capsys, "list", "--library", "gum")
    assert code == 0 and out.startswith("gum.")
    code, out = run(capsys, "search", "uncertainty", "--json")
    assert code == 0 and isinstance(json.loads(out), list)
    first = json.loads(out)[0]
    code, out = run(capsys, "describe", f"{first['library']}.{first['function']}", "--json")
    assert code == 0 and json.loads(out)["function"] == first["function"]
    assert run(capsys, "describe", "nodot")[0] == 1
    assert run(capsys, "list", "--library", "nope")[0] == 1


def test_call_unknown_function_and_range(capsys):
    """An unknown function is exit 1; a number over the limit is exit 3."""
    assert run(capsys, "call", "gum.nope", "x=1")[0] == 1
    assert run(capsys, "convert", "1e301", "m", "ft")[0] == 3


def test_pyproject_scripts():
    """pyproject.toml names both console scripts and exact dependencies."""
    import tomllib

    data = tomllib.loads((Path(__file__).resolve().parent.parent / "python" / "pyproject.toml").read_text())
    project = data["project"]
    assert project["scripts"] == {"ricemath": "ricemath_core.cli:entry", "ricemath-mcp": "ricemath_core.server:main"}
    assert project["version"] == "0.1.0" and project["license"] == "MIT OR Apache-2.0"
    assert all("==" in d for d in project["dependencies"])
