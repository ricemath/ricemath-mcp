# AGENTS.md: rules for every agent and person working in this repository

1. This repository is public. No file names a private machine, a private path, a secret, a development branch or a
   person other than the copyright holder (Kevin J. Rice, info@ricemath.com).
2. Do not publish, push, tag, register a name or open an account. The owner does these steps.
3. The plan is `docs/design/plan.md`. It has the tool list, the error form, the tests and the tickets. Where a task text
   and the plan differ, the task text is right. The name of the repository and of the package is `ricemath-mcp`.
4. The server calls the published Python packages `pyrmath<name>`. It never computes a result by itself and never
   guesses a value. An error is a structured answer that names the field.
5. No telemetry. The server reads assistant.json of installed pyrmath packages. It opens no network connection except to a database that the user names (`--mongodb`), no port except with `--http` (loopback), and reads no file except a SQLite file that the user names (`--sqlite`, or the variable RICEMATH_SQLITE). The hosted mode (`python -m ricemath_core.apify_standby`) is the one exception: it listens on all addresses, has no database tool and opens no file that somebody names.
6. Tests: pytest and pytest-bdd under `tests/`. Start with a failing test. No test uses the network. A test writes only
   under `tmp_path`.
7. `tests/fixtures/pilot/` has the specifications, stubs and fixtures of the four pilot libraries at the commits in
   `COMMITS.txt`. Do not edit them. `uncertain` has no specification folder: its catalog entries come from its `.pyi` file.
8. The gate uses the Python environment `$RICEMATH_MCP_ENV` (default `~/.local/share/ricemath-mcp-env`). It has `mcp`, the four
   pilot packages, pytest, pytest-bdd and ruff. A run has no network and installs nothing.
9. Each function has type hints and a docstring in plain words. Files that a user reads are in plain short sentences.
10. `tools/gate.sh` must end with `GATE GREEN`.
11. Put new files in a folder, not in the repository root.
