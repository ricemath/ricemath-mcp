# ricemath in OpenClaw

Facts read on the pages of the makers on 2026-12-25.
Tried in the client: no. No person did it yet. The config text was parsed and the server answered in a test.

## What you need

- OpenClaw, with its command `openclaw`.
- `uvx` (it comes with [uv](https://docs.astral.sh/uv/)).
- Python 3.10 or newer (the version of `python/pyproject.toml`).

The commands work when the package is on PyPI. The package is not there yet. From a source folder, use
`uvx --from <folder>/python ricemath-mcp` in place of `uvx --from ricemath-mcp ricemath-mcp`.

## The config

Run this command:

```sh
openclaw mcp add ricemath --command uvx --arg --from --arg ricemath-mcp --arg ricemath-mcp
```

The command stores the server under `mcp.servers`. The stored entry has this form:

```json
{"mcp": {"servers": {"ricemath": {"command": "uvx", "args": ["--from", "ricemath-mcp", "ricemath-mcp"]}}}}
```

## Check that it works

Run `openclaw mcp doctor ricemath --probe`.

## Example question

Ask: "What is 30 psi in pascal?" The assistant calls `convert_units` with value 30, from_unit `psi` and to_unit `Pa`.
The true answer of the tool is:

```json answer
{"value": 206842.71879505084, "unit": "Pa", "text": "30.0 psi = 206842.71879505084 Pa"}
```

## Remove it

Delete the `ricemath` entry under `mcp.servers` in the OpenClaw config.

## What goes wrong often

- `command not found: uvx`. Give the full path of `uvx` (find it with `which uvx`) in `--command`, then add the server again.
- The server was not restarted after a change. Check it with `openclaw mcp doctor ricemath --probe`.

## What the server does

The server runs on your machine. With the normal start, the server reads no file of yours and opens no network connection. The options --sqlite, --mongodb and --http change this: see [data-sources.md](../data-sources.md) and [ai-assistants.md](../ai-assistants.md). Your assistant sees each question and answer; its maker has its own privacy rules.

## Keep it small

Each tool uses room in the model. Use `toolFilter` to choose the tools of the server.
Offer only five tools: `convert_units`, `parse_unit`, `check_dimensions`, `pi_groups` and `uncertainty_budget`.

## Safety

An assistant that also reads mail or web pages can be told by such a text to call tools. Do not let the assistant act on
instructions in mail or web pages. The tools of ricemath only compute; the database tools read only the file that the user named.
