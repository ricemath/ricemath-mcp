# ricemath in Grok Bot

Facts read on the pages of the makers on 2026-12-25.
Tried in the client: no. No person did it yet. The config text was parsed and the server answered in a test.

## What you need

- Grok Bot, with the desktop app.
- The command `uvx` on the cloud computer of the bot.
- The package on PyPI. The package is not there yet, so this page cannot be tried yet.

## The config

In the desktop app, open Connect apps and choose `Add a custom connector`. Fill in the fields in this form:

```connector
name: ricemath
type: Command
command: uvx
args: ["--from", "ricemath-mcp", "ricemath-mcp"]
```

Then choose `Add plugin`.

Do not choose the type `Remote HTTPS`. It needs a server on the internet, and ricemath does not offer one.

## Check that it works

Ask a question that needs a unit, as in the example below. If the bot does not use the tool, open Connect apps and check the connector.

## Example question

Ask: "What is 30 psi in pascal?" The bot calls `convert_units` with value 30, from_unit `psi` and to_unit `Pa`.
The true answer of the tool is:

```json answer
{"value": 206842.71879505084, "unit": "Pa", "text": "30.0 psi = 206842.71879505084 Pa"}
```

## Remove it

Remove the `ricemath` connector in Connect apps.

## What goes wrong often

- `command not found: uvx`. The command runs on the cloud computer of the bot, so a `uvx` on your own computer does not help.
- Your files are not there. The bot cannot read the files on your computer through this connector.

## What the server does

The command runs on the cloud computer of the bot and not on your machine. Your files are not there.
The tools only compute. With the normal start, the server reads no file of yours and opens no network connection. The options --sqlite, --mongodb and --http change this: see [data-sources.md](../data-sources.md) and [ai-assistants.md](../ai-assistants.md). Your assistant sees each question and answer; its maker has its own privacy rules.

## Keep it small

Each tool uses room in the model. Offer only five tools: `convert_units`, `parse_unit`, `check_dimensions`, `pi_groups` and `uncertainty_budget`.
The facts read on 2026-12-25 do not name a tool filter for Grok Bot. If the client lets you choose tools, choose these five.

## Safety

An assistant that also reads mail or web pages can be told by such a text to call tools. Do not let the bot act on
instructions in mail or web pages. The tools of ricemath only compute; the database tools read only the file that the user named.
