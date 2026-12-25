# Changelog

## Unreleased

- Setup pages for Claude Code, Claude Desktop, OpenAI Codex, VS Code, Gemini CLI, LM Studio and Cursor in `docs/clients/`. A test parses each config block and starts the server. No person tried them in the clients yet.

- New tool `uncertainty_propagate`. It takes a formula, inputs with std_dev and correlations, and answers the nominal value, the std_dev and the contribution of each input. The formula is read with a safe tree walk, never with `eval`. The rule is first order.
- New tool `dimensionless_number`. It computes a named number such as `Re` from inputs in SI or with a unit, and checks each dimension.
- `propagate_uncertainty` is unchanged; its text says to use `uncertainty_propagate` for your own formula.

- Each tool has a title and the read-only marks (`readOnlyHint` true, `destructiveHint` false). Each input has a description in the schema. The server sends its version, its website and short instructions.
- `uncertainty_budget` converts the unit of each component to the result unit. It lists the contribution and the variance share of each component. An unknown component key is an InputError.
- The installed package now has its catalog file (`pilot.json`) and a `py.typed` marker.
- `__version__` matches the version in `python/pyproject.toml`.
- CI builds the wheel and runs `ricemath list --json` and `ricemath convert 30 psi Pa` from outside the checkout.

- The catalog has the Python signature of each function (catalog version 2). `describe_function` lists the inputs with
  their types and keeps the Rust signature as `rust_signature`. `call_function` takes lists, texts and booleans, and
  gives only JSON.
