# Changelog

## Unreleased

- Each tool has a title and the read-only marks (`readOnlyHint` true, `destructiveHint` false). Each input has a description in the schema. The server sends its version, its website and short instructions.
- `uncertainty_budget` converts the unit of each component to the result unit. It lists the contribution and the variance share of each component. An unknown component key is an InputError.
- The installed package now has its catalog file (`pilot.json`) and a `py.typed` marker.
- `__version__` matches the version in `python/pyproject.toml`.
- CI builds the wheel and runs `ricemath list --json` and `ricemath convert 30 psi Pa` from outside the checkout.

- The catalog has the Python signature of each function (catalog version 2). `describe_function` lists the inputs with
  their types and keeps the Rust signature as `rust_signature`. `call_function` takes lists, texts and booleans, and
  gives only JSON.
