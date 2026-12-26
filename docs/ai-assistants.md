# ricemath for AI assistants

ricemath-mcp lets an AI assistant call the ricemath measurement libraries. The server runs on your machine.
With the normal start, the server reads no file of yours and opens no network connection. The options --sqlite, --mongodb and --http change this: see [data-sources.md](data-sources.md) and [ai-assistants.md](ai-assistants.md). Your assistant sees each question and answer; its maker has its own privacy rules. It never computes a result by itself: each answer comes from a ricemath library.

## How to get it

The package `ricemath-mcp` is not published yet. When it is, install it with `pip install ricemath-mcp`.
The package has two commands: `ricemath-mcp` (the server) and `ricemath` (the command line).

## Install for each client

Each client has a page. `tested here` means that a test parsed the config text and the server answered.
`tried in the client` means that a person did it in the client. No person did it yet.

| Client | Page | tested here | tried in the client |
| --- | --- | --- | --- |
| Claude Code | [claude-code.md](clients/claude-code.md) | yes | no |
| Claude Desktop | [claude-desktop.md](clients/claude-desktop.md) | yes | no |
| OpenAI Codex and the ChatGPT desktop app | [openai-codex.md](clients/openai-codex.md) | yes | no |
| VS Code | [vs-code.md](clients/vs-code.md) | yes | no |
| Gemini CLI | [gemini-cli.md](clients/gemini-cli.md) | yes | no |
| LM Studio | [lm-studio.md](clients/lm-studio.md) | yes | no |
| Cursor | [cursor.md](clients/cursor.md) | yes | no |
| Grok Bot | [grok-bot.md](clients/grok-bot.md) | yes | no |
| Hermes | [hermes.md](clients/hermes.md) | yes | no |
| OpenClaw | [openclaw.md](clients/openclaw.md) | yes | no |

## Five example questions

Each answer below is the output of the tool. A test checks it (`tests/test_page_answers.py`).

### 1. What is 30 psi in pascal?

Tool: `convert_units` with value 30, from_unit `psi`, to_unit `Pa`.

```json answer-1
{"value": 206842.71879505084, "unit": "Pa", "text": "30.0 psi = 206842.71879505084 Pa"}
```

### 2. Are metres and seconds the same dimension?

Tool: `check_dimensions` with `m` and `s`.

```json answer-2
{"same": false, "dimension_a": "L", "dimension_b": "T"}
```

### 3. What is the combined standard uncertainty of three components?

Tool: `uncertainty_budget` with standard deviations 0.1, 0.2 and 0.2, unit `m`.

```json answer-3
{"combined_standard_uncertainty": 0.30000000000000004, "coverage_factor": 1.9599639845400538, "expanded_uncertainty": 0.5879891953620162, "unit": "m", "components": [{"name": "component 1", "contribution": 0.1, "share": 0.1111111111111111}, {"name": "component 2", "contribution": 0.2, "share": 0.4444444444444444}, {"name": "component 3", "contribution": 0.2, "share": 0.4444444444444444}]}
```

Each component may have a `unit`. The tool converts every value to the result unit. Here a ruler has 1 mm and a tape has 1 m, and the answer is in `mm`:

```json answer-3b
{"combined_standard_uncertainty": 1000.000499999875, "coverage_factor": 1.9599639845400538, "expanded_uncertainty": 1959.9649645218012, "unit": "mm", "components": [{"name": "ruler", "contribution": 1.0, "share": 9.99999000001e-07}, {"name": "tape", "contribution": 1000.0, "share": 0.9999990000010001}]}
```

### 4. What dimensionless groups come from these variables?

Tool: `pi_groups` with F (`M L T^-2`), rho (`M L^-3`), v (`L T^-1`) and d (`L`). The repeating variables are rho, v and d.

```json answer-4
{"groups": [{"name": "pi_1", "exponents": {"F": 1, "rho": -1, "v": -2, "d": -2}}]}
```

### 5. What is a unit that does not exist?

Tool: `parse_unit` with `furlongs_per_fortnightly`. The error names the field.

```json answer-5
{"error": "UnknownUnitError", "message": "text is not a known unit: furlongs_per_fortnightly", "limit": null, "field": "text", "unit": null}
```

### 6. What is the uncertainty of x times y when x and y are correlated?

Tool: `uncertainty_propagate` with the formula `x*y`, x = 2 (std_dev 0.1), y = 3 (std_dev 0.2), a correlation r = 0.5 and the unit `m^2`. The rule is first order. All inputs must be in one consistent set of units.

```json answer-6
{"nominal": 6.0, "std_dev": 0.6082762530298221, "unit": "m^2", "contributions": [{"name": "x", "sensitivity": 3.0, "contribution": 0.30000000000000004}, {"name": "y", "sensitivity": 2.0, "contribution": 0.4}]}
```

### 7. What is the Reynolds number of this flow?

Tool: `dimensionless_number` with the symbol `Re`, a density of 1 g/cm^3, a speed of 1 m/s, a length of 10 cm and a viscosity of 1 mPa*s. The tool converts each unit and checks each dimension.

```json answer-7
{"value": 100000.0, "unit": "1", "name": "Reynolds number", "definition": "rho v l / mu"}
```

## The command `ricemath`

    ricemath list [--library LIB]
    ricemath search WORDS...
    ricemath describe LIB.FUNCTION
    ricemath call LIB.FUNCTION name=value ... [--variant V]
    ricemath convert 30 psi Pa
    ricemath batch LIB.FUNCTION --csv FILE [name=value ...]
    ricemath ... --json

The batch command reads the CSV file named by `--csv`. Its first line has the input names. It writes CSV with the
inputs, the result and an `error` column. Use `batch_call` in an assistant for the same work on many rows.

Exit codes: 0 success. 1 a library error, or a batch row with an error. 2 bad usage. 3 a value out of range. 4 a library is not installed.

## HTTP on your own computer

Use this only when an assistant cannot start a program and reaches a server only over Streamable HTTP. Else use stdio.

    export RICEMATH_MCP_TOKEN=<a secret of at least 32 characters>
    ricemath-mcp --http --port 8765

With no token set, the server makes one and prints it one time to standard error. You can also use `--token-file FILE`.
There is no option for the token itself. The server needs `uvicorn` and `starlette`. Without them it ends with exit code 4.

A config example:

    {"url": "http://127.0.0.1:8765/mcp", "headers": {"Authorization": "Bearer <token>"}}

A wrong or missing token gives 401. A foreign `Host` or `Origin` gives 403. A body over 1 MiB gives 413.
The server refuses a host that is not a loopback address, unless you give `--i-have-a-tls-proxy`.
This is not a public service. It is for the own computer of the user.

## Tool marks

Every tool is read-only: it has `readOnlyHint` true and `destructiveHint` false, so an assistant need not ask before each call. The server sends short instructions at start. Each input has a description in the tool schema.

## Errors

Each error has five keys: `error`, `message`, `limit`, `field` and `unit`.

## Limits

A number must be finite and at most 1e300 in size. A text has at most 200 characters. A unit text has at most 64.

## Licence

MIT OR Apache-2.0.
