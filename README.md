# ricemath-mcp

Lets an AI assistant use the [ricemath](https://ricemath.com) libraries to calculate, so that it does not guess numbers.
It has two parts: a server for the Model Context Protocol (MCP), and the command `ricemath`.

**State: under construction. Nothing is released yet.**

The first version covers units, dimensions and measurement uncertainty. It runs on your own computer and sends nothing to us.

The server covers 73 libraries with 2678 mathematical functions. An assistant can call 1766 of them. The other 912 can only be searched and described: a function that the search marks `callable: false` is used in the Python package itself (`pip install <package>`, the line the answer gives).

Licence: MIT OR Apache-2.0, at your choice.

Questions or a function that you need: requests@ricemath.com

## Skill file

Assistants with a shell can use the folder `skills/ricemath/` instead of the server. See `docs/skill.md`.
