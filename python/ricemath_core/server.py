"""The MCP server: search_functions, describe_function and call_function over the catalog."""

from __future__ import annotations

from typing import Any

from mcp.server.mcpserver import MCPServer

from . import calls, catalog
from .errors import ToolError

mcp = MCPServer("ricemath")


def _wrap(fn: Any, *args: Any, **kwargs: Any) -> Any:
    """Run a tool body and turn a ToolError into the structured answer."""
    try:
        return fn(*args, **kwargs)
    except ToolError as exc:
        return exc.to_dict()


@mcp.tool()
def search_functions(query: str, limit: int = 10) -> Any:
    """Search the catalog by words of the summary. Returns at most `limit` rows."""
    return _wrap(catalog.search_functions, query, limit)


@mcp.tool()
def describe_function(library: str, function: str) -> Any:
    """Return the full catalog entry of a function."""
    return _wrap(catalog.describe_function, library, function)


@mcp.tool()
def call_function(library: str, function: str, inputs: dict[str, Any], variant: str | None = None) -> Any:
    """Call a function of a pilot library with named inputs."""
    return _wrap(calls.call_function, library, function, inputs, variant)


def main() -> None:
    """Run the server on stdio."""
    mcp.run()


if __name__ == "__main__":
    main()
