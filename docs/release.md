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

## Hosted server (remote)

`python/server.json` also lists the hosted server in the list `remotes`. Its type is `streamable-http`, its url is
`https://{apify_username}--ricemath-mcp.apify.actor/mcp`, and the variable `apify_username` is the user name of your
own Apify account. The header `Authorization` is required and secret. Its value is never written in the file: the
registry asks each user for the Bearer token and the Apify API token.

When you publish the file, check these points:

- **With the package.** Keep `packages` and `remotes`. Both entries are checked by `tools/check_release.py`.
- **Without the package.** A hosted server alone can be listed without the PyPI package. Then leave out the list
  `packages`, keep `remotes`, and run `python3 tools/check_release.py`. It must still print `RELEASE CHECK OK`.
- Never put a real token or a real user name in the file. The check fails when it finds one.
