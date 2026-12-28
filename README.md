# ricemath-mcp

Lets an AI assistant use the [ricemath](https://ricemath.com) libraries to calculate, so that it does not guess numbers.
It has two parts: a server for the Model Context Protocol (MCP), and the command `ricemath`.

The normal start runs on your own computer and sends nothing to us. A hosted mode for a server is in `docs/apify.md`; there, your numbers go to that server.

The package `ricemath-mcp` is not on PyPI yet. The math libraries that it calls are on PyPI.

The server covers 73 libraries with 2626 mathematical functions. An assistant can call 2033 of them. The other 593 can only be searched and described: a function that the search marks `callable: false` is used in the Python package itself (`pip install <package>`, the line the answer gives).

Licence: MIT OR Apache-2.0, at your choice.

Questions or a function that you need: requests@ricemath.com

## Skill file

Assistants with a shell can use the folder `skills/ricemath/` instead of the server. See `docs/skill.md`.
