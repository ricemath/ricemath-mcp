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


def load_library(library: str) -> ModuleType:
    """Import the package of a library or raise NotInstalledError."""
    package = PACKAGES.get(library)
    if package is None:
        raise ToolError("InputError", f"unknown library: {library}", field="library")
    try:
        return importlib.import_module(package)
    except ImportError as exc:
        raise NotInstalledError(library, package) from exc
