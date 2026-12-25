"""The MCP server: search_functions, describe_function and call_function over the catalog."""

from __future__ import annotations

from typing import Any

from mcp.server.mcpserver import MCPServer

from . import calls, catalog, measure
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


@mcp.tool()
def convert_units(value: float, from_unit: str, to_unit: str) -> Any:
    """Convert a number from one unit to another. Returns value, unit and text."""
    return _wrap(measure.convert_units, value, from_unit, to_unit)


@mcp.tool()
def parse_unit(text: str) -> Any:
    """Parse a unit text. Returns the unit, its dimension and its factor to SI."""
    return _wrap(measure.parse_unit, text)


@mcp.tool()
def check_dimensions(expression_a: str, expression_b: str) -> Any:
    """Say whether two unit texts have the same dimension."""
    return _wrap(measure.check_dimensions, expression_a, expression_b)


@mcp.tool()
def pi_groups(variables: list[dict[str, Any]], repeating: list[str]) -> Any:
    """Find the dimensionless groups (Buckingham pi) of variables with dimensions."""
    return _wrap(measure.pi_groups, variables, repeating)


@mcp.tool()
def uncertainty_budget(components: list[dict[str, Any]], unit: str | None = None) -> Any:
    """Combine standard uncertainties into a combined and an expanded uncertainty.

    Each component may have std_dev, sensitivity (default 1), unit and sensitivity_unit. Every
    value is converted to the result unit, which is `unit` or else the unit of the first component
    with one. The answer lists each component's contribution and variance share. An unknown key
    is an InputError.
    """
    return _wrap(measure.uncertainty_budget, components, unit)


@mcp.tool()
def propagate_uncertainty(nominal: float, std_dev: float, function: str) -> Any:
    """Propagate a standard deviation through one of: x_times_x, x_minus_x, x_over_x, cos_x, sqrt_x."""
    return _wrap(measure.propagate_uncertainty, nominal, std_dev, function)


def main() -> None:
    """Run the server on stdio."""
    mcp.run()


if __name__ == "__main__":
    main()
