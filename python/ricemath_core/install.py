"""Install lines of the pilot libraries and the check that a library is installed."""

from __future__ import annotations

import importlib
from types import ModuleType

from .errors import ToolError

PACKAGES: dict[str, str] = {
    "units-glue": "pyrmathunitsglue",
    "dimensional": "pyrmathdimensional",
    "gum": "pyrmathgum",
    "uncertain": "pyrmathuncertain",
}


class NotInstalledError(ToolError):
    """The Python package of a library is not installed."""

    def __init__(self, library: str, package: str) -> None:
        """Name the package and the install line."""
        line = install_line(package)
        super().__init__(
            "NotInstalledError",
            f"the package {package} is not installed; install it with: {line}",
            field="library",
        )
        self.library = library
        self.package = package
        self.install_line = line


def install_line(package: str) -> str:
    """Return the pip line that installs a package."""
    return f"pip install {package}"


def package_of(library: str) -> str | None:
    """Return the Python package of a library from the pilot list or the catalog index, else None."""
    if library in PACKAGES:
        return PACKAGES[library]
    from . import catalog  # late: the catalog imports this module

    return next((row["package"] for row in catalog.index() if row["library"] == library), None)


def load_library(library: str) -> ModuleType:
    """Import the package of a library or raise NotInstalledError."""
    package = package_of(library)
    if package is None:
        raise ToolError("InputError", f"unknown library: {library}", field="library")
    try:
        return importlib.import_module(package)
    except ImportError as exc:
        raise NotInstalledError(library, package) from exc
