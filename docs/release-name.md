# Publish the package `ricemath`

The folder `python-name/` builds the package `ricemath`. It has no code. It needs the package `ricemath-mcp` of the same version.
Nothing is published without the word of the owner. No workflow of this repository publishes.

Steps for the owner:

1. Publish `ricemath-mcp` first (folder `python/`), at the version in `python/pyproject.toml`.
2. Run `tools/gate.sh`. The last line must be `GATE GREEN`.
3. Build the package: `python -m build python-name`.
4. Check the files in `python-name/dist/`: the name is `ricemath`, the one dependency is `ricemath-mcp` of the same version.
5. Upload with `twine upload python-name/dist/*`.
6. In a clean environment run `pip install ricemath` and then `ricemath search "dew point"`.
