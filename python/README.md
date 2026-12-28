# ricemath-mcp (Python package)

This package has an MCP server (`ricemath-mcp`) and a command (`ricemath`) for the ricemath measurement libraries.
The server covers 73 libraries with 2678 mathematical functions. An assistant can call 2138 of them. The other 540 can only be searched and described; use those in the Python package itself.

The server runs on your machine. With the normal start, the server reads no file of yours and opens no network connection. The options --sqlite, --mongodb and --http change this: see docs/data-sources.md and docs/ai-assistants.md. Your assistant sees each question and answer; its maker has its own privacy rules.

    ricemath convert 30 psi Pa
    206842.71879505084 Pa

The commands, the exit codes and five worked examples are on the page for AI assistants in the repository (docs/ai-assistants.md).

Licence: MIT OR Apache-2.0.
