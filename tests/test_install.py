"""Tests of the install lines and the missing-library error."""

import importlib
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))

from ricemath_core import install
from ricemath_core.errors import ToolError


def block_import(monkeypatch, package: str) -> None:
    """Make the import of one package fail."""
    real = importlib.import_module

    def fake(name, *args, **kwargs):
        if name == package:
            raise ImportError(name)
        return real(name, *args, **kwargs)

    monkeypatch.setattr(install.importlib, "import_module", fake)


@pytest.mark.parametrize("library,package", sorted(install.PACKAGES.items()))
def test_not_installed_names_package_and_line(monkeypatch, library, package):
    """NotInstalledError names the package and the install line."""
    block_import(monkeypatch, package)
    with pytest.raises(install.NotInstalledError) as info:
        install.load_library(library)
    err = info.value.to_dict()
    assert err["error"] == "NotInstalledError" and err["field"] == "library"
    assert package in err["message"] and f"pip install {package}" in err["message"]
    assert info.value.install_line == f"pip install {package}"


def test_installed_and_unknown():
    """An installed library loads; an unknown name is an InputError that names the field."""
    assert install.load_library("gum").__name__ == "pyrmathgum"
    with pytest.raises(ToolError) as info:
        install.load_library("nope")
    assert info.value.field == "library"
