# ricemath for AI assistants: plan (MCP server, `ricemath` command, one catalog)

Status: plan only. No code, no library, no catalog file, no `server.json`, no `SKILL.md` and no page is written by this plan. No ticket is created, no name is registered, no account is opened, no pull request is opened at another project, no server is started, nothing is published.

Sources (checked by hand on 2026-12-23 by the owner, used as given; not opened again in this run):
- Library facts: 86 Rust `no_std` libraries, 3,267 functions, version 0.1.2, licence MIT OR Apache-2.0. One repository per library, `ricemath/ricemath-<name>`, default branch `main`. Examples: `ricemath/ricemath-psychro`, `ricemath/ricemath-units-glue`. A language or host is a directory in the library repository. Swift and PHP are the two exceptions the owner made.
- Published now: crates.io `ricemath-<name>`; PyPI `pyrmath<name>` (wheels `cp311-abi3` for Linux x86_64 and aarch64 with glibc, macOS Intel and ARM, Windows x64; a musl wheel for about 23 packages only); npm `@ricemath/<name>` (ES module with one wasm file, 0.3 to 1.0 MB unpacked). C library `capi/` for all 86, with release archives for Linux x86_64 and aarch64, macOS Intel and ARM, Windows x64.
- Specification: `spec/<library>/<function>.yaml` with `id`, `summary`, `variants`, inputs (`name`, `unit`, `description`, `range` min and max), outputs (`name`, `unit`, `description`), and test data. Example page: `raw.githubusercontent.com/ricemath/ricemath-psychro/main/spec/psychro/hum_ratio_from_rel_hum.yaml`.
- Fixtures: each library has fixture files with input rows and expected results; every binding replays them.
- Website: ricemath.com is static files built by a generator from the repositories. The generator writes one page per library and language, one page per function, and `search-index.json` with one entry `[library, function, summary, group, page]` per function. A user page comes from `docs/<name>.md`.
- Hand test on 2026-12-23 (Python 3.14, `pip install pyrmathunitsglue mcp`, versions 0.1.2 and 2.4.1): a stdio server of 15 lines with one tool `convert_units(value, from_unit, to_unit)` that calls `pyrmathunitsglue.convert_text` answered `initialize`, `tools/list` and `tools/call`. 30 psi gave 206842.71879505084 Pa. Metres to seconds gave a structured error made from `DimensionMismatchError`. In MCP Python 2 the server class is `mcp.server.mcpserver.MCPServer` (formerly `FastMCP`).
- Python functions have no run-time type data: `inspect.signature(pyrmathunitsglue.convert_text)` is `(value, from_, to)`. The catalog therefore comes from the specification files and the `.pyi` files.
- MCP: the stable revision on 2026-12-23 is 2026-07-28; the core protocol is stateless. The official registry stores metadata only; the package must be on PyPI or npm first, then a `server.json` and the `mcp-publisher` tool are used.
- OpenAI announced the end of custom GPTs for 2026-12-11. The state after that day is not checked. No custom GPT is planned.
- A security report of December 2026 found thousands of harmful listings in one public skill directory. Skill files go into ricemath repositories only.

Not checked in this run (offline; one page at a time from a listed host was not possible here, so nothing below was read again). Each item is `not checked` until a ticket records a result:
- The current client set-up pages of Claude Desktop, Claude Code, ChatGPT desktop, Codex CLI, Gemini CLI, Cursor, VS Code, LM Studio and Grok (config file paths and keys). The config text in section 5 is written from general knowledge and is marked as such.
- Whether each client can start a local stdio server. Only the ones marked "believed" in section 5 are expected to; all others are `not checked`.
- Size and download time of all 86 PyPI wheels and npm packages together.
- Prices of any hosting for the remote options in section 6.
- Free names on PyPI, npm, the MCP registry and ricemath.com for `ricemath`, `ricemath-mcp`, and the `ricemath` command name.
- Whether the MCP registry accepts a `server.json` placed in a sub-folder of a repository. Section 11 gives the assumption.
- Whether the four pilot libraries have spec files and `.pyi` files with the exact function names used below. The names here are the Python names of the packages on PyPI; the spec file names are `not checked`.

---

## 1. The catalog

One machine-readable file, `catalog.json`, lists every function of every library. Three consumers read it: the MCP server, the `ricemath` command, and the website (which publishes it as `ricemath.com/catalog.json` and builds `llms.txt` from it).

Generation. A generator script `tools/gen_catalog.py` in the code repository (section 7) reads:
- every `spec/<library>/<function>.yaml` in the library repositories, from a checkout pinned by commit; and
- the `.pyi` stub file of the Python package of the same library, for the Python call form (the run-time signature has no types, section "Facts").

The generator writes one object per function. Shape (one function shown; the field order is fixed so the file is stable):

    {
      "catalog_version": 1,
      "library": "units-glue",
      "function": "convert_text",
      "summary": "Convert a number with a unit to another unit, text form.",
      "variants": ["si", "ip"],
      "inputs": [
        {"name": "value", "unit": "any", "description": "...", "range": {"min": null, "max": null}},
        {"name": "from", "unit": "text", "description": "source unit", "range": null},
        {"name": "to", "unit": "text", "description": "target unit", "range": null}
      ],
      "outputs": [{"name": "result", "unit": "given by to", "description": "..."}],
      "errors": ["DimensionMismatchError"],
      "python_call": "pyrmathunitsglue.convert_text(value, from_, to)",
      "js_call": "not checked",
      "spec_path": "spec/units-glue/convert_text.yaml",
      "page": "https://ricemath.com/units-glue/convert_text/"
    }

The example values are placeholders to show the shape; the real values come from the spec files in ticket AI-01.

Rules for the file:
- Exactly one entry for each specification file, in sorted order by `(library, function)`. The count of entries equals the count of spec files; the test in AI-02 proves it.
- `unit` is a string taken from the spec file. A spec file with no unit for an input gets `"unit": null`, which the server reports as `unit not given`; it is never guessed.
- `errors` lists the error names the spec file or the `.pyi` declares. No error name is invented; an empty list is written as `[]`.
- Nothing from logs or from files outside the library repositories enters the catalog.
- The catalog holds no user data and no SkyBuild state. It is a product file built from the specifications.

Drift check. The gate runs `tools/gen_catalog.py --check`. It regenerates the file in memory from the pinned checkout and compares the bytes with the committed `catalog.json`. A difference fails the gate with the message "regenerate catalog". A second check compares the count of spec files with the count of entries. Both checks run offline: the checkout is in the repository or in the pinned archive of the test fixtures, not fetched.

Where it is published. The website build copies `catalog.json` to `ricemath.com/catalog.json`. `search-index.json` stays as the generator already writes it; it is derived from the same catalog (one entry per function, the five-field form given in the facts). The server and the command read the catalog from the installed package (a file inside the wheel or npm package), so no network call is needed to answer a question.

`llms.txt`. The website generator writes `llms.txt` from the same catalog data: a header with the project name and the install line, then one line per library with its page link, then the functions of the pilot libraries. The text is generated, not written by hand. The drift check covers `llms.txt` too (same regeneration and comparison).

Sizes. 3,267 functions. Each entry is estimated at 1 to 3 KB, so the whole file is estimated at 3 to 10 MB. This is an estimate, not checked. If it is large for the server package, the pilot ships only the four libraries' part (about 4 libraries, count not checked) and the rest is loaded per library (section 3).

---

## 2. The server tools

The MCP server (stdio transport, protocol revision 2026-07-28) exposes a few tools over the catalog, plus named measurement tools. It does not expose one tool for each of the 3,267 functions: the client's tool list would be too long to read, and a few tools keep the context small.

Generic tools (over the catalog):

| Tool | Input | Output | Limits |
|---|---|---|---|
| `search_functions` | `query` (string, 1 to 200 characters), `limit` (integer, 1 to 50, default 10) | list of `{library, function, summary}` | query words are matched against the catalog summary; no regex |
| `describe_function` | `library` (string), `function` (string) | the full catalog entry (inputs with unit and range, outputs with unit, errors) | unknown function returns a structured error |
| `call_function` | `library`, `function`, `variant` (string, optional, default first variant), `inputs` (object of name to number or short string) | `{outputs: {name: {value, unit}}, library, function, variant}` | input strings at most 200 characters; numbers finite; a range breach returns an error |
| `batch_call` | `library`, `function`, `variant` (optional), `rows` (array of input objects) | array of results, one per row, each result as in `call_function` or an error | at most 1,000 rows per call (limit and limit plus one tested in AI-11) |

Named measurement tools (the ones an assistant should prefer for everyday questions):

| Tool | Input | Output | Worked example |
|---|---|---|---|
| `convert_units` | `value` (number), `from_unit` (string, 1 to 64 characters), `to_unit` (string) | `{value, unit, text}` where `value` is the converted number and `unit` is `to_unit` as parsed | 30 psi to Pa gives `206842.71879505084` with unit `Pa` (hand test, 2026-12-23) |
| `parse_unit` | `text` (string, 1 to 64 characters) | `{unit, dimension, factor_to_si}` | `psi` gives the pressure dimension; the factor is returned, not guessed |
| `check_dimensions` | `expression_a`, `expression_b` (short unit texts) | `{same: true or false, dimension_a, dimension_b}` | metres and seconds give `same: false` (dimensions from `pyrmathdimensional.parse_dimension`) |
| `pi_groups` | `variables` (array of `{name, dimension}`, at most 20), `repeating` (array of three names) | `{groups: [{name, exponents}]}` with the dimensionless exponents | a Buckingham pi call on the reynolds set gives one group, shown in the page (values not checked here) |
| `uncertainty_budget` | `components` (array of `{name, std_dev, unit}`, at most 50), `unit` | `{combined_standard_uncertainty, coverage_factor, expanded_uncertainty, unit}` | the three functions of `pyrmathgum` in the order they are used |
| `propagate_uncertainty` | `nominal` (number), `std_dev` (number, at least 0), `function` (one of a fixed list of 5 expressions) | `{nominal, std_dev, unit}` from `pyrmathuncertain.Uncertain` | a nominal 10.0 with std dev 0.5 gives the same result as the library fixture row (row numbers in AI-05) |

Every result carries a unit. A number without a unit is never returned: a function that has no output unit in the spec returns `"unit": null` and the text says so.

Errors. Every tool error is structured, with the same keys:

    {
      "error": "DimensionMismatchError",
      "message": "cannot convert from length to time",
      "limit": null,
      "field": "to_unit",
      "unit": null
    }

- `error` is the error name from the library (or `InputError`, `LimitError`, `NotInstalledError` for the server's own checks).
- `limit` is the limit that was broken, when there is one: for example `{"name": "rows", "max": 1000, "got": 1001}`, or the range from the spec `{"name": "value", "min": 0, "max": 1, "got": 2.5}`.
- `field` names the input; `unit` is the expected unit when the error is about a unit.
- The message is plain text in English, with no traceback.

Fixture replay. Each tool that calls a function replays the library's fixture rows (section 8). The reply for each row is compared with the expected value in the fixture.

---

## 3. Language and install

Two candidate servers. Both read the same catalog and call the same library functions.

| Point | Python server (PyPI wheels; `uvx` or `pipx`) | Node server (npm wasm packages; `npx`) |
|---|---|---|
| Hand test | Done on 2026-12-23 (Python 3.14, MCP 2.4.1, pyrmathunitsglue 0.1.2) | Not done |
| Platforms | wheels for Linux x86_64 and aarch64 (glibc), macOS Intel and ARM, Windows x64; musl wheel for about 23 packages only | any platform Node runs on, including musl; wasm is one file per package |
| What the user must have | Python 3.11 or later and `uv` or `pipx`; `uvx` downloads the wheel on first use | Node.js (with `npx`) |
| Packages to download | one package per library, on first use; the server depends on the four pilot packages | one `@ricemath/<name>` per library, on first use |
| Start time | `not checked` (the hand test did not time the start) | `not checked` |
| Size | the wheels: `not checked` | 0.3 to 1.0 MB unpacked per package |
| Function coverage | the Python package has the functions of the spec (checked by AI-01 for the four pilot libraries) | `not checked`; the wasm build may not have every function |

All 86 packages at once. Not checked. The server downloads only the library a call needs: a call to a library that is not installed returns `NotInstalledError` with the package name and the install line, and the server does not install packages by itself.

Recommendation: **the Python server over the PyPI wheels, started with `uvx`**. Reason: the path is tested end to end on the owner's machine (the hand test), the four pilot libraries are on PyPI, and the MCP Python package is the stable one the owner has checked. The cost is the musl gap (about 23 packages have a musl wheel; an Alpine user gets a source build or an error, both to be tested in AI-06). The Node server is kept as a second implementation only if the wasm build has the same catalog coverage (a coverage probe in the AI-13 to AI-19 range, owner decision 3).

No terminal (a person who does not use a command line). Options:
- A one-file bundle that a desktop assistant opens. The format for that is `not checked` on 2026-12-24; the owner checks the current desktop-extension format of Claude Desktop before any build.
- A single-file Python executable built with a bundler (PyInstaller or similar). Build size and antivirus false positives: `not checked`.
- Recommendation: the bundle format of the desktop client, if it exists in the owner's check; otherwise the one-command `uvx` line in the page, with a screenshot-free step list. Owner decision 4.

---

## 4. The command `ricemath`

The command reads the same catalog and calls the same call path as the server (one Python module `ricemath_core` used by both; ticket AI-07). It installs as a console script of the server package, so `uvx ricemath` runs it without installing.

Subcommands:

    ricemath list [--library LIB]
    ricemath search WORDS...            # e.g. ricemath search pressure
    ricemath describe LIB.FUNCTION      # full entry as text
    ricemath call LIB.FUNCTION name=value ... [--variant V]
    ricemath convert 30 psi Pa          # same as convert_units
    ricemath ... --json                 # one JSON object on stdout

Worked example:

    $ ricemath convert 30 psi Pa
    206842.71879505084 Pa

    $ ricemath convert 1 m s --json
    {"error": "DimensionMismatchError", "message": "cannot convert from length to time", "limit": null, "field": "to_unit", "unit": null}

Exit codes:
- `0`: success.
- `1`: the function ran but returned a library error (for example a dimension mismatch), with the error on stdout (text or JSON).
- `2`: bad usage (unknown subcommand, missing argument, wrong option).
- `3`: input out of the spec range or input text over the length limit.
- `4`: library not installed (`NotInstalledError`).

Standard input: none. A call reads no file (section 9). Output goes to stdout only; errors are printed to stdout in the same form as the server, so an agent that runs shell commands reads one format.

---

## 5. Client set-up

Each client is listed with: whether a local server (started by the client on the user's machine) works, and whether a remote server is needed. "believed" means the owner expects it from general knowledge; the ticket AI-20 to AI-28 checks each one before the page is written.

| Client | Local server | Remote needed | Config location and key (to check) |
|---|---|---|---|
| Claude Desktop | believed to work | no (believed) | JSON file with key `mcpServers` (believed) |
| Claude Code | believed to work | no | `claude mcp add` command (believed) |
| ChatGPT desktop | `not checked` | `not checked` | `not checked` |
| Codex CLI | believed to work | no (believed) | TOML file with `[mcp_servers.<name>]` (believed) |
| Gemini CLI | believed to work | no (believed) | JSON file with key `mcpServers` (believed) |
| Cursor | believed to work | no (believed) | `.cursor/mcp.json` with `mcpServers` (believed) |
| VS Code | believed to work | no (believed) | `.vscode/mcp.json` with key `servers` (believed) |
| LM Studio | believed to work | no (believed) | `mcp.json` with `mcpServers` (believed) |
| Grok | `not checked` | `not checked` | `not checked` |

The config text (the same for all JSON clients, with the key name changed where the table says so). It is written from general knowledge and is the form the page will show after AI-20 checks it:

    {
      "mcpServers": {
        "ricemath": {
          "command": "uvx",
          "args": ["--from", "ricemath-mcp", "ricemath-mcp"]
        }
      }
    }

Package and entry-point names (`ricemath-mcp`) are placeholders until the free-name check (section 11).

Page section per client: the file path, the text above, the restart step, and one check question ("ask: what is 30 psi in Pa?"; the answer is the value in section 2). A client that is `not checked` gets a section that says so and points to the command (`ricemath`) and the skill file (below).

Skill file `SKILL.md` for agents that run shell commands: one file in the ricemath code repository (`skills/ricemath/SKILL.md`), with the list of subcommands, the exit codes and two examples. It is not installed from any directory of other people's skills. The skill file is part of ticket AI-30; a test checks that the subcommands it names exist in the command's help output.

Tests for each config text (section 8): a test loads the text as JSON (or TOML for Codex) and checks the keys and that the `command` is the one the package names.

---

## 6. Remote endpoint (options only; not built)

Chat apps on the web and on phones cannot start a program on the user's computer. They need a server on the internet. This plan builds none of it: the static-site rule ("static files, no server") would be broken. The owner decides (owner decision 5).

Option A: a stateless function that runs the wasm build of the library, with a request limit.
- Cost for a month: `not checked`. Formula: cost = requests times the provider price per request, plus the compute time. The owner reads the price on the provider's page.
- Limits: request size (the batch limit of 1,000 rows, section 2), a per-address request limit, and a maximum run time.
- Abuse risks: a request flood raises the bill; no login means no per-user limit; a bad client can send large batches.
- The owner operates: the provider account, the billing alert, the rate limit, and the log of errors (without input text).

Option B: a small container running the Python server over HTTP (the streamable HTTP transport of the MCP stable revision).
- Cost for a month: `not checked`. A small host runs at a fixed monthly price; the price is read from the host's page.
- Limits: a fixed memory and CPU size; a rate limit on the reverse proxy.
- Abuse risks: a fixed price does not stop a flood, so the proxy must limit requests; the container runs as a non-root user with no file write access.
- The owner operates: the host, the image updates, certificates, and the restart after a crash.

Option C: no remote endpoint. Web and phone users get the page and the command for desktops; the chat apps that need a remote server are listed as "not served".
- Cost: zero. Risk: the user base that needs the web is not reached.
- The owner operates: nothing.

Recommendation: **option C now**, and option A as the first remote step if the owner wants the web reach, because it has the lowest fixed cost and the abuse limit is a request count. This is a recommendation, not a decision.

---

## 7. Where the code lives

The code covers all libraries, so it is not a directory of one library. Two options:
- **A new public repository** `ricemath/ricemath-mcp` (name `not checked`): one place for the server, the command, the catalog generator and the skill file. Clear licence and release. Needs the owner to create it (owner step 1).
- **A folder in a shared repository** (for example a `tools/ai/` folder in the existing ricemath site repository): no new account step, but the release of the package is tied to the site repository and the package's own README and `server.json` sit in a sub-folder.

Recommendation: **a new public repository, `ricemath/ricemath-mcp`**, because the package page (section 10) and the `server.json` need a repository of their own, and the licence (MIT OR Apache-2.0) is then stated once. The owner creates it first (owner step 1). No ticket adds a file at the root of any repository: the package files go into `ricemath-mcp/python/` and `ricemath-mcp/skills/`, and `server.json` goes into `ricemath-mcp/python/` (see section 11 for the assumption).

Library repositories change only in the ticket that adds a spec file or a stub file. No ticket in this plan changes a library's code. The pilot library repositories (`ricemath/ricemath-units-glue`, `ricemath/ricemath-psychro` and the two others) are read for the catalog only.

---

## 8. Tests

Every ticket's test runs with no network and no model. Each test is a pytest file (`tests/test_*.py`) or a pytest-bdd feature (`tests/features/*.feature` with a step module `tests/test_bdd_<feature>.py`).

- **Tool replay.** Each tool that calls a library replays that library's fixture rows and compares the result with the expected value in the fixture. Tolerance is the one the library's own test uses.
- **Protocol test over stdio.** A script client starts the server as a subprocess, sends `initialize`, `tools/list` and `tools/call` (with `convert_units` 30 psi to Pa), and checks the answers. Runs in under 1 second; no network.
- **Catalog one-entry test.** The catalog has exactly one entry for each spec file (AI-02). The test counts the spec files in the pinned checkout and the catalog entries and compares them.
- **Catalog drift test.** `tools/gen_catalog.py --check` gives no difference (section 1).
- **Config text tests.** Each client's config text loads as JSON or TOML and has the right keys (section 5).
- **Command tests.** `list`, `search`, `describe`, `call`, `convert` and `--json` each have one test; the exit codes 0 to 4 each have one test; unknown subcommand and missing argument are tested.
- **Edge cases** for every new or changed function: empty input, `None`, wrong type, zero, one, the limit and limit plus one (rows 1,000 and 1,001; text 200 and 201 characters), very long text, unicode in unit names, a repeated call, and a restart of the server in the middle of a session.
- **Time bound.** Tests use no absolute wall-clock bound; the protocol test has a generous timeout only to stop a hang.
- **Host requirements.** A test that starts a program or skips for a missing tool has an entry in `.skybuild/host-requirements.json`; a test that reads only test data has a `not_required` line with the reason.

---

## 9. Safety

- The server reads no file (no config file, no log, no user file). The catalog is read from the installed package.
- The server opens no network connection. Remote options (section 6) are not built.
- Inputs are numbers and short texts. Length limits: unit text 64 characters, function name 100, query 200, string input 200. A number must be finite (`NaN` and infinity are rejected with `InputError`).
- `batch_call` has a row limit of 1,000 and a `pi_groups` limit of 20 variables. Limits are tested at the value and at the value plus one.
- No tool runs code from the user. No `eval`, no `exec`, no expression parser: the uncertainty function is one of a fixed list of 5 expressions.
- Output carries no input text beyond the echo of the field that failed.
- Dependencies: the server depends on the four pilot packages and the MCP package; each new dependency is named in the ticket that adds it.
- The server runs as the user who started it. It writes nothing.

---

## 10. Documentation in two places

1. **The package page.** The README of the PyPI package and the npm package, and the fields of `server.json`: name, description, the install line, the licence, the repository link. Written by ticket AI-29 from the same text as the site page.
2. **The page on ricemath.com** from the file `docs/ai-assistants.md`. The page has: what it is, how to get it, the install for each client (section 5), five example questions with their answers, the `ricemath` command (section 4), errors (section 2), limits (section 9), and the licence.

Five example questions, with answers computed by the library and checked by its fixture (the answers are not given here, only the questions; the page gets the numbers from AI-05):
1. What is 30 psi in pascal? (`convert_units`)
2. Are metres and seconds the same dimension? (`check_dimensions`)
3. What is the combined standard uncertainty of three components? (`uncertainty_budget`)
4. What dimensionless groups come from these variables? (`pi_groups`)
5. What is a unit that does not exist? (the error example, from `parse_unit`)

The page is the work's "done" mark (task definition). It is in plain words.

---

## 11. Publishing (owner steps; no ticket does these)

Each step is done by the owner. None is reversible once done.

| # | Step | Can it be undone? |
|---|---|---|
| 1 | Create the repository `ricemath/ricemath-mcp` (decision 2) | deleting is possible but leaves a name trail |
| 2 | Check the free names on PyPI (`ricemath-mcp`, `ricemath`), npm (`@ricemath/...` scope) and the MCP registry | checking is free and reversible |
| 3 | Publish the first PyPI release of the server package | a published version number cannot be reused; the package name stays |
| 4 | Publish the npm package (only if decision 3 chooses Node) | an npm version cannot be overwritten; unpublish is limited by time |
| 5 | Publish `server.json` with `mcp-publisher` to the MCP registry (after step 3, the package must exist first) | registry entries are kept; an update needs a new version |
| 6 | Open an entry at any client's directory (a directory of MCP servers, the client's own listing) | the listing may be cached or indexed even after removal |
| 7 | Publish the ricemath.com page (a new deploy of the static site) | the page is public at once |

Assumption on `server.json`: the official registry reads a `server.json` that is found next to the package metadata (the owner checks the placement before step 5; `not checked`). The file goes in `ricemath-mcp/python/`, not in a repository root.

Nothing in this plan is published by the workers. Sending any of these outward is an owner action.

---

## 12. Work and hours

Estimates by the author of this plan; the basis is the ticket size. Basis: size s is 2 hours of model-session work plus tests, size m is 6 hours, size l is 16 hours. These numbers are estimates, not measurements; the first ticket (AI-01) measures the real cost and the later hours are adjusted then.

| Part | Tickets | Size count | Hours (basis) |
|---|---|---|---|
| Pilot: catalog for 4 libraries, server with the named tools, command, tests, page | AI-01 to AI-08 | 4 s, 4 m, 0 l | 4×2 + 4×6 = 32 h |
| All libraries: catalog for 86, batch and limits, `llms.txt`, group tickets | AI-10 to AI-19 (AI-13 to AI-19 counted as 7 m) | 1 s, 8 m, 1 l | 2 + 48 + 16 = 66 h |
| Client pages and skill file | AI-20 to AI-30 | 9 s, 2 m, 0 l | 9×2 + 2×6 = 30 h |

Total: about 128 hours. The pilot's 32 hours are the first estimate to be measured by AI-01. The pilot is the first and the only part that is needed before the rest is decided.

---

## 13. Ticket list

Pilot chain first (the four measurement libraries: `ricemath/ricemath-units-glue` (`pyrmathunitsglue`), `pyrmathdimensional`, `pyrmathgum`, `pyrmathuncertain`). Repository names of the last three are `not checked`; they follow the PyPI names.

Each ticket: title, size, files, criteria (Given / When / Then), test. No ticket adds a file at a repository root, adds more than 50 functions or 30 files, or exceeds 3000 changed lines. No ticket uses a model session as a review. Every ticket that adds a way to call a function replays fixture rows.

**Pilot chain**

- **AI-01. Catalog generator for the four pilot libraries.** Size m. Files: `tools/gen_catalog.py`, `tests/test_gen_catalog.py`, `catalog/pilot.json` (generated). Criteria: Given the four pinned spec folders, when the generator runs, then it writes one entry per spec file in sorted order (the count is the spec count). Given a spec file with no unit for an input, then the entry has `"unit": null`. Test: `tests/test_gen_catalog.py::test_one_entry_per_spec_file`.
- **AI-02. Catalog one-entry and drift tests.** Size s. Files: `tests/test_catalog_drift.py`. Criteria: Given the generated catalog, when the drift check runs, then a changed spec byte fails with "regenerate catalog". Given an extra spec file, then the count test fails. Test: `tests/test_catalog_drift.py`.
- **AI-03. `llms.txt` from the catalog.** Size s. Files: `tools/gen_llms.py`, `tests/test_gen_llms.py`. Criteria: Given the catalog, when `llms.txt` is generated, then it has one line per library and the drift check covers it. Test: `tests/test_gen_llms.py`.
- **AI-04. Generic tools over the catalog.** Size m. Files: `python/ricemath_core/catalog.py`, `python/ricemath_core/calls.py`, `python/ricemath_core/server.py`, `tests/test_tools_generic.py`, `tests/features/generic_tools.feature`, `tests/test_bdd_generic_tools.py`. Criteria: Given the query `pressure`, when `search_functions` runs, then it returns at most the limit (limit and limit plus one tested). Given an unknown function, then `describe_function` returns a structured error with the field name. Given a number out of range, then `call_function` returns `LimitError`-form with `limit` set. Replay: the fixture rows of the four libraries.
- **AI-05. Named measurement tools.** Size m. Files: `python/ricemath_core/measure.py`, `tests/test_tools_named.py`, `tests/features/named_tools.feature`, `tests/test_bdd_named_tools.py`. Criteria: Given 30 psi and Pa, when `convert_units` runs, then the value is 206842.71879505084 and the unit is Pa. Given metres and seconds, then `DimensionMismatchError` is returned with the field `to_unit`. Given the `pi_groups` fixture, then the groups equal the fixture. Given the uncertainty fixture rows, then `propagate_uncertainty` and `uncertainty_budget` equal them.
- **AI-06. Protocol test over stdio.** Size s. Files: `tests/test_mcp_stdio.py`. Criteria: Given the server started as a subprocess, when the script client sends `initialize`, `tools/list` and `tools/call`, then each answer is valid and the 30 psi answer is returned. Given Alpine (musl) without a wheel, then the test reports the install line and skips with a host-requirements entry. Test: `tests/test_mcp_stdio.py`.
- **AI-07. The command `ricemath`.** Size m. Files: `python/ricemath_core/cli.py`, `tests/test_cli.py`, `tests/features/cli.feature`, `tests/test_bdd_cli.py`. Criteria: Given `ricemath convert 30 psi Pa`, then the output is the value and unit and the exit code is 0. Given a dimension mismatch, then the exit code is 1. Given an unknown subcommand, then the exit code is 2. Given a value out of range, then the exit code is 3. Given a missing library, then the exit code is 4. Given `--json`, then the output is one valid JSON object.
- **AI-08. Pilot page and package readme.** Size s. Files: `docs/ai-assistants.md`, `python/README.md` (in `ricemath-ai`). Criteria: Given the five example questions, when the page is built, then each answer is the value the test in AI-05 proves. Given the client sections, then each config text is tested (AI-20 onwards). Test: a build check of the page with the answers checked by `tests/test_page_answers.py`.

**All libraries**

- **AI-10. Catalog for all 86 libraries.** Size l. Files: `catalog/catalog.json` (generated), `tools/gen_catalog.py` (extended), `tests/test_catalog_all.py`. Criteria: Given the 86 pinned checkouts, when the generator runs, then the count of entries is 3,267 (the spec count). Given the drift check, then a changed byte fails. Test: `tests/test_catalog_all.py`. Note: the catalog is published in a separate step; the generator is the same.
- **AI-11. `batch_call` with a row limit.** Size m. Files: `python/ricemath_core/batch.py`, `tests/test_batch.py`, `tests/features/batch.feature`, `tests/test_bdd_batch.py`. Criteria: Given 1,000 rows, then the batch runs. Given 1,001 rows, then `LimitError` with `limit.max` 1000 and `got` 1001. Given one bad row among good rows, then only that row is an error. Test: replay of the fixture rows.
- **AI-12. Install lines for each pilot library and the missing-library error.** Size s. Files: `python/ricemath_core/install.py`, `tests/test_install.py`. Criteria: Given a library that is not installed, then `NotInstalledError` names the package and the install line. Test: `tests/test_install.py`.
- **AI-13 to AI-19.** Reserved for one ticket per group of about 10 libraries (size m each): catalog entries are added by the generator; each group's tool replay is tested. Exact groups are chosen when AI-10 has run. Each group ticket lists its files and its replay test.

**Client pages and skill**

- **AI-20. Claude Desktop section.** Size s. Files: `docs/ai-assistants.md` (section), `tests/test_config_claude_desktop.py`. Criteria: Given the config text, then it loads as JSON with the key `mcpServers`. The client's own format is checked first and the result recorded in the test's docstring; if the format differs, the section says `not checked`.
- **AI-21. Claude Code section.** Size s. Files: section, `tests/test_config_claude_code.py`. Same pattern.
- **AI-22. Codex CLI section.** Size s. Files: section, `tests/test_config_codex.py` (TOML). Same pattern.
- **AI-23. Gemini CLI section.** Size s. Same pattern.
- **AI-24. Cursor section.** Size s. Same pattern.
- **AI-25. VS Code section.** Size s. Key `servers` (believed). Same pattern.
- **AI-26. LM Studio section.** Size s. Same pattern.
- **AI-27. ChatGPT desktop and Grok sections.** Size s. Both are `not checked`: the section says so, and the page gives the command and the skill file as the way in.
- **AI-28. Client sections, combined check.** Size m. Files: `tests/test_config_all.py`. Criteria: Given all sections, then each config text is parsed and the `command` is `uvx` with the package name.
- **AI-29. Package readme and `server.json` fields.** Size m. Files: `python/README.md`, `python/server.json`. Criteria: Given the fields, then the test checks the name, description, licence and repository link. Publishing is owner step 5.
- **AI-30. Skill file `SKILL.md`.** Size s. Files: `skills/ricemath/SKILL.md`, `tests/test_skill.py`. Criteria: Given the file, then each subcommand named in it exists in the command's help output and the exit codes match section 4.

---

## Owner decisions

Each decision is a choice the owner must make. The recommendation is not a decision.

1. **Server language.**
   - Options: (a) Python server over PyPI wheels, `uvx`; (b) Node server over npm wasm packages, `npx`; (c) both.
   - Recommendation: (a). The hand test passed, the four pilot libraries are on PyPI, and the Node coverage is `not checked`.
2. **Where the code lives.**
   - Options: (a) new public repository `ricemath/ricemath-mcp`; (b) a folder in the site repository.
   - Recommendation: (a), so the package page and `server.json` have their own repository and licence.
3. **Second implementation (Node).**
   - Options: (a) not built; (b) built after the Python pilot if wasm coverage matches the catalog.
   - Recommendation: (a) until a coverage probe (one of the AI-13 to AI-19 group tickets, reading the wasm export list) shows the coverage.
4. **No-terminal install.**
   - Options: (a) the desktop client's bundle format, if the owner's check confirms it; (b) a single-file executable built with a bundler; (c) `uvx` line only.
   - Recommendation: (a) if confirmed; otherwise (c) for the pilot.
5. **Remote endpoint.**
   - Options: (a) stateless function running the wasm build with a request limit; (b) small container running the Python server over HTTP; (c) no remote endpoint.
   - Recommendation: (c) now; (a) as the first remote step if web reach is wanted. Cost and limits in section 6 are `not checked` for prices.
6. **Publishing the package names.**
   - Options: (a) publish `ricemath-mcp` on PyPI; (b) a different name chosen after the free-name check.
   - Recommendation: (b) if the free-name check fails for `ricemath-mcp`; otherwise (a).
7. **Catalog size in the server package.**
   - Options: (a) all 3,267 functions in the package; (b) the four pilot libraries in the package, the rest installed per library.
   - Recommendation: (b) for the pilot; (a) if the package size stays small (`not checked`).
8. **Client directory listings.**
   - Options: (a) list at client directories after the pilot; (b) no listing.
   - Recommendation: (a) only after the page is live, because listings are hard to remove (owner step 6).

## Owner steps

These are outward-facing or irreversible. No worker does them.

- Step 1: create the repository `ricemath/ricemath-mcp` (decision 2).
- Step 2: check the free names on PyPI, npm, the MCP registry and ricemath.com.
- Step 3: publish the first PyPI release of the server package.
- Step 4: publish the npm package only if decision 1 chooses Node.
- Step 5: publish `server.json` with `mcp-publisher` after step 3.
- Step 6: add a listing at a client directory, if decision 8 says so.
- Step 7: publish the ricemath.com page (static deploy).
- Step 8: decide the remote endpoint (decision 5); no ticket builds it.

## Summary of the recommendations

- Server: Python over PyPI wheels with `uvx` (decision 1).
- Code: new repository `ricemath/ricemath-mcp` (decision 2).
- Catalog: one generated `catalog.json` from the spec files and `.pyi` stubs, with a drift check and `llms.txt` from the same data.
- Remote: none now; stateless function as the first remote step if needed.
- Pilot first: AI-01 to AI-08 for the four measurement libraries.
