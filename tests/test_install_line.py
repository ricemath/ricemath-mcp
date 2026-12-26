"""Tests of the install fields in search results, the plain question and the package ricemath."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python"))
sys.path.insert(0, str(ROOT / "tools"))

import check_name_package  # pyright: ignore[reportMissingImports]
from ricemath_core import catalog, cli  # pyright: ignore[reportMissingImports]

FIELDS = {"python_package", "install", "npm_package", "page", "released"}


def run(capsys, *argv):
    """Run the command; return the exit code and stdout."""
    code = cli.main(list(argv))
    return code, capsys.readouterr().out


def test_search_text_shows_install_line_and_page(capsys):
    """Given the catalog, when a person searches dew point, then the line and the page show."""
    code, out = run(capsys, "search", "dew point")
    assert code == 0
    assert "pip install pyrmathpsychro" in out and "https://ricemath.com/psychro/" in out


def test_plain_question_finds_the_same_functions(capsys):
    """The plain question gives the same functions as the two words."""
    plain = catalog.search_functions("how do I calculate the dew point in python", 20)
    short = catalog.search_functions("dew point", 20)
    assert [(r["library"], r["function"]) for r in plain] == [(r["library"], r["function"]) for r in short]
    assert (
        "pip install pyrmathpsychro"
        in run(capsys, "search", "how", "do", "I", "calculate", "the", "dew", "point", "in", "python")[1]
    )


def test_json_has_the_five_fields(capsys):
    """With --json each result has the five fields."""
    code, out = run(capsys, "search", "dew point", "--json")
    rows = json.loads(out)
    assert code == 0 and rows and all(FIELDS <= set(r) for r in rows)
    top = rows[0]
    assert top["python_package"] == "pyrmathpsychro" and top["released"] is True
    assert top["install"] == "pip install pyrmathpsychro" and top["page"] == "https://ricemath.com/psychro/"


def test_unreleased_library_has_no_install_line(monkeypatch, capsys):
    """A library with no package says not released yet and has no install line."""
    rows = tuple({**r, "package": ""} if r["library"] == "psychro" else r for r in catalog.index())
    monkeypatch.setattr(catalog, "index", lambda: rows)
    fields = catalog.install_fields("psychro")
    assert fields["released"] is False and fields["install"] is fields["npm_package"] is None
    out = run(capsys, "search", "dew point")[1]
    assert "not released yet" in out and "pip install pyrmathpsychro" not in out


def test_language_chooses_the_first_install_line(monkeypatch):
    """With an npm word and an npm package, the npm line is first; else pip."""
    rows = tuple({**r, "npm_package": "@ricemath/psychro"} if r["library"] == "psychro" else r for r in catalog.index())
    monkeypatch.setattr(catalog, "index", lambda: rows)
    assert catalog.install_fields("psychro", True)["install"] == "npm install @ricemath/psychro"
    assert catalog.install_fields("psychro")["install"] == "pip install pyrmathpsychro"
    assert catalog.search_functions("dew point in javascript", 3)[0]["install"].startswith("npm install")
    assert catalog.search_functions("dew point in python", 3)[0]["install"].startswith("pip install")


def test_language_name_is_not_a_search_word():
    """A language name alone does not match functions; a query of only a language name gives nothing."""
    assert catalog.search_functions("python", 5) == []


def test_name_package_builds_offline_with_one_dependency():
    """The package ricemath builds offline, depends on one package and holds no code."""
    assert check_name_package.problems(ROOT) == []
