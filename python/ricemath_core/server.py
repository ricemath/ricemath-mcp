"""The MCP server: search_functions, describe_function and call_function over the catalog."""

from __future__ import annotations

import argparse
import asyncio
import os
from typing import Annotated, Any

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations
from pydantic import Field

from . import __version__, batch, calls, catalog, measure, mongo_source, named_tools, sqlite_source, table_compute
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
        str, Field(description="Words of your question. They are matched with names, summaries and groups.")
    ],
    limit: Annotated[
        int, Field(description="Most rows to return, an integer from 1 to 50. At most 20 come back.")
    ] = 10,
    library: Annotated[str | None, Field(description="Only search this library. Default: all libraries.")] = None,
    group: Annotated[str | None, Field(description="Only this group of functions, as list_groups gives it.")] = None,
) -> Any:
    """Search all libraries by words. Returns at most 8 rows with library, function, summary, inputs and install line.

    Each row has callable. A row with callable false cannot be called here: use that function in the Python package
    itself, with the install line of the row. A callable row comes first when the scores are the same.
    """
    return _wrap(catalog.search_functions, query, limit, library, group)


@mcp.tool(title="List groups", annotations=READ_ONLY)
def list_groups(
    library: Annotated[
        str | None, Field(description="A library name. Default: list the libraries with a count each.")
    ] = None,
) -> Any:
    """List the groups of a library with title and count, or the libraries with functions and callable counts."""
    return _wrap(catalog.list_groups, library)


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


@mcp.tool(title="Call function for many rows", annotations=READ_ONLY)
def batch_call(
    library: Annotated[str, Field(description="Name of a pilot library, as the search answer gives it.")],
    function: Annotated[str, Field(description="Name of a function of that library.")],
    rows: Annotated[
        list[dict[str, Any]],
        Field(description="From 1 to 1000 rows. Each row is an object of named inputs, as call_function takes them."),
    ],
    variant: Annotated[
        str | None, Field(description="Variant of the function, or null for the default variant.")
    ] = None,
    shared: Annotated[
        dict[str, Any] | None,
        Field(description="Inputs that are the same for all rows. A name must not also be in a row."),
    ] = None,
) -> Any:
    """Call a function once for each row, at most 1000 rows. Returns one result or error per row, in order, with good and failed counts. In the hosted mode a call that runs out of time returns the finished rows with complete false and next_row: send the rest from next_row on. Put inputs that are the same for all rows into shared."""
    return _wrap(batch.batch_call, library, function, rows, variant, shared)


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
    """Propagate a standard deviation through one of: x_times_x, x_minus_x, x_over_x, cos_x, sqrt_x.

    These five are fixed test cases. For your own formula, use uncertainty_propagate.
    """
    return _wrap(measure.propagate_uncertainty, nominal, std_dev, function)


@mcp.tool(title="Propagate uncertainty through a formula", annotations=READ_ONLY)
def uncertainty_propagate(
    formula: Annotated[
        str,
        Field(
            description=(
                "A formula of 1 to 500 characters. It may use numbers, the input names, pi, + - * / **, "
                "and sqrt, exp, ln, log10, sin, cos, tan, asin, acos, atan, sinh, cosh, tanh, abs. "
                "An exponent must be a number or an input."
            )
        ),
    ],
    inputs: Annotated[
        list[dict[str, Any]],
        Field(description=("From 1 to 30 inputs. Each has name, value and std_dev. A std_dev of 0 is an exact input.")),
    ],
    correlations: Annotated[
        list[dict[str, Any]] | None,
        Field(description="Correlations between inputs. Each has a, b (input names) and r from -1 to 1."),
    ] = None,
    unit: Annotated[str | None, Field(description="Unit text of the result, or null. It is only a label.")] = None,
) -> Any:
    """Propagate uncertainty through a formula of several inputs, with correlations.

    The rule is first order. All inputs must be in one consistent set of units: the tool does not
    check units inside the formula. The answer has nominal, std_dev, unit and, for each input, its
    sensitivity and contribution.
    """
    return _wrap(measure.uncertainty_propagate, formula, inputs, correlations, unit)


@mcp.tool(title="Dimensionless number", annotations=READ_ONLY)
def dimensionless_number(
    symbol: Annotated[str, Field(description="Symbol of the number, for example Re. From 1 to 64 characters.")],
    inputs: Annotated[
        dict[str, Any] | None,
        Field(
            description=(
                "Map from input name to a number in SI units, or to {value, unit}. "
                "Leave it out to get the definition and the inputs that are needed."
            )
        ),
    ] = None,
) -> Any:
    """Compute a named dimensionless number such as Re. Without inputs, give its definition and needs."""
    return _wrap(measure.dimensionless_number, symbol, inputs)


def register_sqlite(app: MCPServer, sources: dict[str, str]) -> None:
    """Turn on the read-only SQLite tools for the named sources."""
    sqlite_source.configure(sources)

    @app.tool(title="List tables", annotations=READ_ONLY)
    def list_tables(
        source: Annotated[str, Field(description="Name of a data source, as set at start. Never a path.")],
    ) -> Any:
        """List the tables and views of a SQLite data source."""
        return _wrap(sqlite_source.list_tables, source)

    @app.tool(title="Describe table", annotations=READ_ONLY)
    def describe_table(
        source: Annotated[str, Field(description="Name of a data source, as set at start. Never a path.")],
        table: Annotated[str, Field(description="Name of a table, as list_tables gives it.")],
    ) -> Any:
        """Give the columns, the row count and 3 sample rows of a table."""
        return _wrap(sqlite_source.describe_table, source, table)

    @app.tool(title="Read rows", annotations=READ_ONLY)
    def read_rows(
        source: Annotated[str, Field(description="Name of a data source, as set at start. Never a path.")],
        table: Annotated[str, Field(description="Name of a table, as list_tables gives it.")],
        columns: Annotated[list[str] | None, Field(description="Column names to read, or null for all.")] = None,
        where: Annotated[
            list[dict[str, Any]] | None,
            Field(
                description=(
                    "Terms joined by AND. Each is {column, op, value}. op is one of: "
                    "= != < <= > >= like in is_null not_null. For in, value is a list."
                )
            ),
        ] = None,
        order_by: Annotated[
            list[dict[str, Any]] | None, Field(description="Each item is {column, direction}; direction asc or desc.")
        ] = None,
        limit: Annotated[int, Field(description="Most rows to return, from 1 to 1000. Default 100.")] = 100,
    ) -> Any:
        """Read rows of a table. No SQL text is taken. Answer has rows, columns and truncated."""
        return _wrap(sqlite_source.read_rows, source, table, columns, where, order_by, limit)

    @app.tool(title="Compute from table rows", annotations=READ_ONLY)
    def compute_from_table(
        source: Annotated[str, Field(description="Name of a data source, as set at start. Never a path.")],
        table: Annotated[str, Field(description="Name of a table, as list_tables gives it.")],
        library: Annotated[str, Field(description="Library of the function, for example dimensional.")],
        function: Annotated[str, Field(description="Function to call for each row, for example reynolds.")],
        inputs: Annotated[
            dict[str, Any],
            Field(
                description=(
                    "Each input of the function maps to {column: NAME}, {value: NUMBER} or "
                    "{column: NAME, unit: U, to_unit: V}. The last form converts the column first."
                )
            ),
        ],
        where: Annotated[list[dict[str, Any]] | None, Field(description="Terms as in read_rows, or null.")] = None,
        order_by: Annotated[list[dict[str, Any]] | None, Field(description="Order as in read_rows, or null.")] = None,
        limit: Annotated[int, Field(description="Most rows to use, from 1 to 1000. Default 100.")] = 100,
    ) -> Any:
        """Call a library function for each row. A bad row has its own error. Answer has table, rows_used, truncated."""
        return _wrap(table_compute.compute_from_table, source, table, library, function, inputs, where, order_by, limit)

    @app.tool(title="Uncertainty of a table column", annotations=READ_ONLY)
    def table_uncertainty(
        source: Annotated[str, Field(description="Name of a data source, as set at start. Never a path.")],
        table: Annotated[str, Field(description="Name of a table, as list_tables gives it.")],
        column: Annotated[str, Field(description="Column of repeated readings.")],
        where: Annotated[list[dict[str, Any]] | None, Field(description="Terms as in read_rows, or null.")] = None,
        unit: Annotated[str | None, Field(description="Unit of the column, only named in the answer, or null.")] = None,
    ) -> Any:
        """Give the mean, the standard uncertainty of the mean and the 95 % expanded uncertainty of a column."""
        return _wrap(table_compute.table_uncertainty, source, table, column, where, unit)

    @app.tool(title="Convert a table column", annotations=READ_ONLY)
    def convert_table_column(
        source: Annotated[str, Field(description="Name of a data source, as set at start. Never a path.")],
        table: Annotated[str, Field(description="Name of a table, as list_tables gives it.")],
        column: Annotated[str, Field(description="Column to convert.")],
        from_unit: Annotated[str, Field(description="Unit of the column, for example mm.")],
        to_unit: Annotated[str, Field(description="Unit of the result, for example m.")],
        where: Annotated[list[dict[str, Any]] | None, Field(description="Terms as in read_rows, or null.")] = None,
        limit: Annotated[int, Field(description="Most rows to use, from 1 to 1000. Default 100.")] = 100,
    ) -> Any:
        """Convert a column with units-glue. A bad cell has its own error."""
        return _wrap(table_compute.convert_table_column, source, table, column, from_unit, to_unit, where, limit)


MongoSource = Annotated[str, Field(description="Name of a data source, as set at start. Never a connection text.")]
MongoCollection = Annotated[str, Field(description="Name of a collection, as list_collections gives it.")]
MongoFilter = Annotated[
    dict[str, Any] | None,
    Field(
        description="A filter object. Only these operators: $eq $ne $gt $gte $lt $lte $in $nin $exists $and $or $not."
    ),
]


def register_mongodb(app: MCPServer, names: list[str]) -> None:
    """Turn on the read-only MongoDB tools for the named sources. The connection text is in the environment."""
    mongo_source.configure(names)

    @app.tool(title="List collections", annotations=READ_ONLY)
    def list_collections(source: MongoSource) -> Any:
        """List the collections of a MongoDB data source."""
        return _wrap(mongo_source.list_collections, source)

    @app.tool(title="Describe collection", annotations=READ_ONLY)
    def describe_collection(source: MongoSource, collection: MongoCollection) -> Any:
        """Give field names, types and counts from at most 100 documents."""
        return _wrap(mongo_source.describe_collection, source, collection)

    @app.tool(title="Find documents", annotations=READ_ONLY)
    def find_documents(
        source: MongoSource,
        collection: MongoCollection,
        filter: MongoFilter = None,
        fields: Annotated[list[str] | None, Field(description="Field names to keep, or null for all.")] = None,
        sort: Annotated[
            list[dict[str, Any]] | None, Field(description="Each item is {field, direction}; direction asc or desc.")
        ] = None,
        limit: Annotated[int, Field(description="Most documents to return, from 1 to 1000. Default 100.")] = 100,
    ) -> Any:
        """Read documents. No code is run on the server. Answer has documents and truncated."""
        return _wrap(mongo_source.find_documents, source, collection, filter, fields, sort, limit)

    @app.tool(title="Aggregate documents", annotations=READ_ONLY)
    def aggregate_documents(
        source: MongoSource,
        collection: MongoCollection,
        pipeline: Annotated[
            list[dict[str, Any]],
            Field(description="Stages: $match $project $group $sort $limit $skip $unwind $count. No write stage."),
        ],
        limit: Annotated[int, Field(description="Most documents to return, from 1 to 1000. Default 100.")] = 100,
    ) -> Any:
        """Run a read-only pipeline. Answer has documents and truncated."""
        return _wrap(mongo_source.aggregate_documents, source, collection, pipeline, limit)

    @app.tool(title="Uncertainty of a collection field", annotations=READ_ONLY)
    def collection_uncertainty(
        source: MongoSource,
        collection: MongoCollection,
        field: Annotated[str, Field(description="Field of repeated readings. A dotted path is allowed.")],
        filter: MongoFilter = None,
        unit: Annotated[str | None, Field(description="Unit of the field, only named in the answer, or null.")] = None,
    ) -> Any:
        """Give the mean, the standard uncertainty of the mean and the 95 % expanded uncertainty of a field."""
        return _wrap(mongo_source.collection_uncertainty, source, collection, field, filter, unit)


GENERAL_TOOLS = ("search_functions", "list_groups", "describe_function", "call_function", "batch_call")
PRESENT_NAMED_TOOLS = (
    "convert_units",
    "parse_unit",
    "check_dimensions",
    "pi_groups",
    "uncertainty_budget",
    "propagate_uncertainty",
    "uncertainty_propagate",
    "dimensionless_number",
)


def choose_tools(app: MCPServer, mode: str) -> list[str]:
    """Apply the --tools option: drop the group that the mode leaves out, then add the whole-task tools.

    Default: the general tools, the present named tools and the whole-task tools whose package is installed.
    "general" has no whole-task tool. "named" drops the general tools. "all" adds each whole-task tool of the catalog.
    """
    if mode == "named":
        for name in GENERAL_TOOLS:
            app.remove_tool(name)
    if mode == "general":
        for name in PRESENT_NAMED_TOOLS:
            app.remove_tool(name)
        return []
    present = len(asyncio.run(app.list_tools()))
    return named_tools.register(app, READ_ONLY, mode, present)


def main(argv: list[str] | None = None) -> None:
    """Run the server on stdio, or over HTTP when --http is given. SQLite tools are on only when a source is named."""
    import sys

    parser = argparse.ArgumentParser(prog="ricemath-mcp", add_help=False)
    parser.add_argument("--sqlite", action="append", default=[], metavar="NAME=PATH", help="a SQLite file to read")
    parser.add_argument(
        "--mongodb",
        action="append",
        default=[],
        metavar="NAME",
        help="a MongoDB source; text in RICEMATH_MONGODB_<NAME>",
    )
    parser.add_argument("--tools", choices=(*named_tools.MODES, "default"), default="default")
    args, rest = parser.parse_known_args(sys.argv[1:] if argv is None else argv)
    try:
        sources = sqlite_source.parse_specs(args.sqlite, os.environ.get("RICEMATH_SQLITE"))
        mongo_names = mongo_source.parse_specs(args.mongodb)
    except ValueError as exc:
        parser.error(str(exc))
    if sources:
        register_sqlite(mcp, sources)
    if mongo_names:
        register_mongodb(mcp, mongo_names)
    catalog.index()  # the start reads the index only; a library file is read at its first use
    choose_tools(mcp, args.tools)
    if rest:
        from . import http

        raise SystemExit(http.run(rest))
    mcp.run()


if __name__ == "__main__":
    main()
