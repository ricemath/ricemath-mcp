# Release steps for the owner

These steps are for the owner. None of them is done by the repository tools or by the agent that prepared this page.
Run them in this order.

1. **Version.** Set the same version in `python/pyproject.toml`, `__version__` in `python/ricemath_core/__init__.py`,
   `python/server.json` (both the top `version` and the `packages` entry) and a heading `## VERSION` in `CHANGELOG.md`.
   Run `python3 tools/check_release.py`. It must print `RELEASE CHECK OK`.
2. **Gate.** Run `tools/gate.sh`. The last line must be `GATE GREEN`.
3. **Tag.** Make a tag named for the version on the commit that the gate passed on.
4. **PyPI.** Build the wheel from `python/` and upload it to PyPI. Check that the wheel holds `pilot.json` and `py.typed`.
5. **Registry.** Submit `python/server.json` to the MCP registry. The registry may ask for an ownership line in the
   PyPI README (a line that names the server). This was not checked when this page was written. Add the line to
   `python/README.md` only if the registry asks for it, then repeat steps 1 to 4 with the same version.

The registry file uses the name `io.github.ricemath/ricemath-mcp` and the package `ricemath-mcp`.
