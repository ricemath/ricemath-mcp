"""The MCP server: search_functions, describe_function and call_function over the catalog."""

from __future__ import annotations

from typing import Annotated, Any

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations
from pydantic import Field

from . import __version__, calls, catalog, measure
from .errors import ToolError

READ_ONLY = ToolAnnotations(read_only_hint=True, destructive_hint=False, idempotent_hint=True, open_world_hint=False)

INSTRUCTIONS = (
    "Use the tools for each numeric answer about units, dimensions and uncertainty. "
    "Prefer the named tools over your own arithmetic. "
    "If you do not know a function name, search before you guess. "
    "Give each value with its unit. "
    "An answer with the key error is not a result: read its text and field, and change the input. "
    "No data leaves the machine."
)

mcp = MCPServer(
    "ricemath",
    version=__version__,
    website_url="https://ricemath.com",
    instructions=INSTRUCTIONS,
)


def _wrap(fn: Any, *args: Any, **kwargs: Any) -> Any:
    """Run a tool body and turn a ToolError into the structured answer."""
    try:
        return fn(*args, **kwargs)
    except ToolError as exc:
        return exc.to_dict()


@mcp.tool(title="Search functions", annotations=READ_ONLY)
def search_functions(
    query: Annotated[
        str, Field(description="Words that must all appear in the function summary. From 1 to 200 characters.")
    ],
    limit: Annotated[int, Field(description="Most rows to return, an integer from 1 to 50. Default 10.")] = 10,
) -> Any:
    """Search the catalog by words of the summary. Returns at most `limit` rows."""
    return _wrap(catalog.search_functions, query, limit)


@mcp.tool(title="Describe function", annotations=READ_ONLY)
def describe_function(
    library: Annotated[str, Field(description="Name of a pilot library, as the search answer gives it.")],
    function: Annotated[str, Field(description="Name of a function of that library, as the search answer gives it.")],
) -> Any:
    """Return the full catalog entry of a function."""
    return _wrap(catalog.describe_function, library, function)


@mcp.tool(title="Call function", annotations=READ_ONLY)
def call_function(
    library: Annotated[str, Field(description="Name of a pilot library, as the search answer gives it.")],
    function: Annotated[str, Field(description="Name of a function of that library.")],
    inputs: Annotated[
        dict[str, Any], Field(description="Named inputs of the function, as the describe answer lists them.")
    ],
    variant: Annotated[
        str | None, Field(description="Variant of the function, or null for the default variant.")
    ] = None,
) -> Any:
    """Call a function of a pilot library with named inputs."""
    return _wrap(calls.call_function, library, function, inputs, variant)


@mcp.tool(title="Convert units", annotations=READ_ONLY)
def convert_units(
    value: Annotated[float, Field(description="The number to convert.")],
    from_unit: Annotated[
        str, Field(description="Unit text of the input, for example psi or m. Must have the same dimension as to_unit.")
    ],
    to_unit: Annotated[
        str, Field(description="Unit text of the result, for example Pa. Must have the same dimension as from_unit.")
    ],
) -> Any:
    """Convert a number from one unit to another. Returns value, unit and text."""
    return _wrap(measure.convert_units, value, from_unit, to_unit)


@mcp.tool(title="Parse unit", annotations=READ_ONLY)
def parse_unit(
    text: Annotated[str, Field(description="A unit text, for example kg*m/s^2. Must name a known unit.")],
) -> Any:
    """Parse a unit text. Returns the unit, its dimension and its factor to SI."""
    return _wrap(measure.parse_unit, text)


@mcp.tool(title="Check dimensions", annotations=READ_ONLY)
def check_dimensions(
    expression_a: Annotated[str, Field(description="First unit text. Must name a known unit.")],
    expression_b: Annotated[str, Field(description="Second unit text. Must name a known unit.")],
) -> Any:
    """Say whether two unit texts have the same dimension."""
    return _wrap(measure.check_dimensions, expression_a, expression_b)


@mcp.tool(title="Dimensionless groups", annotations=READ_ONLY)
def pi_groups(
    variables: Annotated[
        list[dict[str, Any]],
        Field(description="Variables, each with a name and a dimension (a unit text or 7 integers)."),
    ],
    repeating: Annotated[
        list[str], Field(description="Names of the repeating variables, taken from variables. Names must be distinct.")
    ],
) -> Any:
    """Find the dimensionless groups (Buckingham pi) of variables with dimensions."""
    return _wrap(measure.pi_groups, variables, repeating)


@mcp.tool(title="Uncertainty budget", annotations=READ_ONLY)
def uncertainty_budget(
    components: Annotated[
        list[dict[str, Any]],
        Field(
            description=(
                "Uncertainty components. Each has std_dev and may have name, sensitivity (default 1), "
                "unit and sensitivity_unit. Other keys are an error."
            )
        ),
    ],
    unit: Annotated[
        str | None,
        Field(description="Unit of the result, or null to use the unit of the first component that has one."),
    ] = None,
) -> Any:
    """Combine standard uncertainties into a combined and an expanded uncertainty.

    Each component may have std_dev, sensitivity (default 1), unit and sensitivity_unit. Every
    value is converted to the result unit, which is `unit` or else the unit of the first component
    with one. The answer lists each component's contribution and variance share. An unknown key
    is an InputError.
    """
    return _wrap(measure.uncertainty_budget, components, unit)


@mcp.tool(title="Propagate uncertainty", annotations=READ_ONLY)
def propagate_uncertainty(
    nominal: Annotated[float, Field(description="The nominal value of the input.")],
    std_dev: Annotated[float, Field(description="Standard deviation of the input. Must be a number.")],
    function: Annotated[str, Field(description="One of: x_times_x, x_minus_x, x_over_x, cos_x, sqrt_x.")],
) -> Any:
    """Propagate a standard deviation through one of: x_times_x, x_minus_x, x_over_x, cos_x, sqrt_x."""
    return _wrap(measure.propagate_uncertainty, nominal, std_dev, function)


def main() -> None:
    """Run the server on stdio."""
    mcp.run()


if __name__ == "__main__":
    main()
