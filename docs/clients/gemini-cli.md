# ricemath in Gemini CLI

Facts read on the pages of the makers on 2026-12-25.
Tried in the client: no. No person did it yet. The config text was parsed and the server answered in a test.

## What you need

- Python 3.10 or newer (the version of `python/pyproject.toml`).
- `uvx` (it comes with [uv](https://docs.astral.sh/uv/)).
- Gemini CLI.

The commands work when the package is on PyPI. The package is not there yet. From a source folder, use
`uvx --from <folder>/python ricemath-mcp` in place of `uvx --from ricemath-mcp ricemath-mcp`.

## The config

Put this text in `~/.gemini/settings.json`, or in `.gemini/settings.json` of a project:

```json
{
  "mcpServers": {
    "ricemath": {
      "command": "uvx",
      "args": ["--from", "ricemath-mcp", "ricemath-mcp"]
    }
  }
}
```

Or run this command:

```bash
gemini mcp add ricemath uvx --from ricemath-mcp ricemath-mcp
```

When the command line reads `--from` as its own option, put the arguments in the file as shown above.

## Check that it works

Run `gemini mcp list`, or start Gemini CLI and type `/mcp`. The server `ricemath` must be in the list.

## Example question

Ask: "What is 30 psi in pascal?" The assistant calls `convert_units` with value 30, from_unit `psi` and to_unit `Pa`.
The true answer of the tool is:

```json answer
{"value": 206842.71879505084, "unit": "Pa", "text": "30.0 psi = 206842.71879505084 Pa"}
```

## Remove it

Delete the `ricemath` entry from `settings.json`. Start Gemini CLI again.

## What goes wrong often

- `command not found: uvx`. Give the full path of `uvx` (find it with `which uvx`) in `command`.
- The client was not restarted. Start it again after a change.

## What the server does

The server runs on your machine. With the normal start, the server reads no file of yours and opens no network connection. The options --sqlite, --mongodb and --http change this: see [data-sources.md](../data-sources.md) and [ai-assistants.md](../ai-assistants.md). Your assistant sees each question and answer; its maker has its own privacy rules.

## Keep it small

Each tool uses room in the model. Offer only five tools: `convert_units`, `parse_unit`, `check_dimensions`, `pi_groups` and `uncertainty_budget`. If the client lets you choose tools, choose these five.

## Safety

An assistant that also reads mail or web pages can be told by such a text to call tools. The tools of ricemath only compute; the database tools read only the file that the user named.
