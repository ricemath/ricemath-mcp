# ricemath in Hermes

Facts read on the pages of the makers on 2026-12-25.
Tried in the client: no. No person did it yet. The config text was parsed and the server answered in a test.

## What you need

- Hermes, with its file `config.yaml`.
- `uvx` (it comes with [uv](https://docs.astral.sh/uv/)).
- Python 3.10 or newer (the version of `python/pyproject.toml`).

The commands work when the package is on PyPI. The package is not there yet. From a source folder, use
`uvx --from <folder>/python ricemath-mcp` in place of `uvx --from ricemath-mcp ricemath-mcp`.

## The config

Put this text in `config.yaml`. The `tools` part is optional; see the part Keep it small below.

```yaml
mcp_servers:
  ricemath:
    command: "uvx"
    args: ["--from", "ricemath-mcp", "ricemath-mcp"]
    tools:
      include: ["convert_units", "parse_unit", "check_dimensions", "pi_groups", "uncertainty_budget"]
```

Then type `/reload mcp` in Hermes. This reads the file again.

## Check that it works

Type `/reload mcp`. The tools have names of the form `mcp__ricemath__convert_units`.

## Example question

Ask: "What is 30 psi in pascal?" The assistant calls `mcp__ricemath__convert_units` with value 30, from_unit `psi` and to_unit `Pa`.
The true answer of the tool is:

```json answer
{"value": 206842.71879505084, "unit": "Pa", "text": "30.0 psi = 206842.71879505084 Pa"}
```

## Remove it

Delete the `ricemath` entry under `mcp_servers` in `config.yaml`. Then type `/reload mcp`.

## What goes wrong often

- `command not found: uvx`. Give the full path of `uvx` (find it with `which uvx`) in `command`.
- The client was not restarted, or the file was not read again. Type `/reload mcp` after each change.

## What the server does

The server runs on your machine. With the normal start, the server reads no file of yours and opens no network connection. The options --sqlite, --mongodb and --http change this: see [data-sources.md](../data-sources.md) and [ai-assistants.md](../ai-assistants.md). Your assistant sees each question and answer; its maker has its own privacy rules.

## Keep it small

Each tool uses room in the model. In `tools`, `include` chooses the tools, and `include` wins over `exclude`.
Offer only five tools: `convert_units`, `parse_unit`, `check_dimensions`, `pi_groups` and `uncertainty_budget`.
The config block above does this.

## Safety

An assistant that also reads mail or web pages can be told by such a text to call tools. Do not let the assistant act on
instructions in mail or web pages. The tools of ricemath only compute; the database tools read only the file that the user named.
