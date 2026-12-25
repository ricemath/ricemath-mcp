# Changelog

## Unreleased

- The installed package now has its catalog file (`pilot.json`) and a `py.typed` marker.
- `__version__` matches the version in `python/pyproject.toml`.
- CI builds the wheel and runs `ricemath list --json` and `ricemath convert 30 psi Pa` from outside the checkout.
