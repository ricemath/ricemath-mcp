"""The command `ricemath`: list, search, describe, call and convert. It uses the same code as the server."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any

from . import batch, calls, catalog, measure
from .errors import ToolError
from .install import NotInstalledError

EXIT_OK, EXIT_LIBRARY, EXIT_USAGE, EXIT_RANGE, EXIT_MISSING = 0, 1, 2, 3, 4


class _Parser(argparse.ArgumentParser):
    """A parser that raises SystemExit(2) and prints its message to stderr."""

    def error(self, message: str) -> Any:
        """Print the usage error and exit with code 2."""
        self.print_usage(sys.stderr)
        print(f"{self.prog}: error: {message}", file=sys.stderr)
        raise SystemExit(EXIT_USAGE)


def build_parser() -> argparse.ArgumentParser:
    """Return the parser with the five subcommands."""
    parser = _Parser(prog="ricemath", description="Measurement tools of the ricemath libraries.")
    sub = parser.add_subparsers(dest="command", required=True, parser_class=_Parser)

    def add(name: str, help_text: str) -> argparse.ArgumentParser:
        """Add a subcommand that has the --json option."""
        p = sub.add_parser(name, help=help_text, description=help_text)
        p.add_argument("--json", action="store_true", help="print one JSON object")
        return p

    p = add("list", "list the functions of the catalog")
    p.add_argument("--library", help="only this library")
    p = add("search", "search the catalog by words")
    p.add_argument("words", nargs="+")
    p = add("describe", "show the entry of LIB.FUNCTION")
    p.add_argument("target", metavar="LIB.FUNCTION")
    p = add("call", "call LIB.FUNCTION with name=value inputs")
    p.add_argument("target", metavar="LIB.FUNCTION")
    p.add_argument("inputs", nargs="*", metavar="name=value")
    p.add_argument("--variant")
    p = add("batch", "call LIB.FUNCTION for each row of a CSV file")
    p.add_argument("target", metavar="LIB.FUNCTION")
    p.add_argument("inputs", nargs="*", metavar="name=value", help="inputs shared by all rows")
    p.add_argument("--csv", required=True, metavar="FILE", help="CSV file with the input names in its first line")
    p.add_argument("--variant")
    p = add("convert", "convert a value between units")
    p.add_argument("value", type=float)
    p.add_argument("from_unit")
    p.add_argument("to_unit")
    return parser


def _split(target: str) -> tuple[str, str]:
    """Split LIB.FUNCTION at the last dot."""
    library, dot, function = target.rpartition(".")
    if not dot or not library or not function:
        raise ToolError("InputError", "use the form LIB.FUNCTION", field="target")
    return library, function


def _inputs(items: list[str]) -> dict[str, Any]:
    """Read name=value pairs; a number stays a number."""
    out: dict[str, Any] = {}
    for item in items:
        name, eq, text = item.partition("=")
        if not eq or not name:
            raise ToolError("InputError", f"{item} is not name=value", field="inputs")
        try:
            out[name] = int(text)
        except ValueError:
            try:
                out[name] = float(text)
            except ValueError:
                out[name] = text
    return out


def _run(args: argparse.Namespace) -> Any:
    """Run the subcommand and return its data."""
    if args.command == "list":
        rows = [
            {"library": r["library"], "function": r["function"], "summary": r["summary"]}
            for r in catalog.all_rows()
            if not args.library or r["library"] == args.library
        ]
        if args.library and not rows:
            raise ToolError("InputError", f"unknown library: {args.library}", field="library")
        return rows
    if args.command == "search":
        return catalog.search_functions(" ".join(args.words), 50)
    if args.command == "describe":
        return catalog.describe_function(*_split(args.target))
    if args.command == "call":
        library, function = _split(args.target)
        return calls.call_function(library, function, _inputs(args.inputs), args.variant)
    return measure.convert_units(args.value, args.from_unit, args.to_unit)


def _batch(args: argparse.Namespace) -> int:
    """Run the batch command: read the CSV file, print CSV (or JSON) and return 1 when a row has an error."""
    library, function = _split(args.target)
    columns, input_rows = batch.read_csv(args.csv)
    answer = batch.batch_call(library, function, input_rows, args.variant, _inputs(args.inputs))
    if args.json:
        print(json.dumps(answer))
    else:
        sys.stdout.write(batch.csv_text(columns, input_rows, answer))
    return EXIT_LIBRARY if batch.has_error(answer) else EXIT_OK


def _search_text(row: dict[str, Any]) -> str:
    """Return the lines of one search result: the function, the install line and the page."""
    lines = [f"{row['library']}.{row['function']}: {row['summary']}"]
    if row["released"]:
        lines.append(f"  {row['install']}")
        if row["npm_package"]:
            lines.append(f"  npm install {row['npm_package']}")
    else:
        lines.append("  not released yet")
    lines.append(f"  page: {row['page']}")
    return "\n".join(lines)


def _text(command: str, data: Any) -> str:
    """Return the plain-text form of a result."""
    if command == "convert":
        return f"{data['value']} {data['unit']}"
    if command == "search":
        return "\n".join(_search_text(r) for r in data)
    if command == "list":
        return "\n".join(f"{r['library']}.{r['function']}: {r['summary']}" for r in data)
    if command == "describe":
        lines = [f"{data['library']}.{data['function']}: {data['summary']}"]
        names = ", ".join(f"{i['name']}: {i['type']}" for i in data["inputs"])
        lines.extend((f"rust signature: {data['rust_signature']}", f"inputs: {names}"))
        if not data["callable"]:
            lines.append(f"callable: false ({data['reason']})")
        return "\n".join(lines)
    return str(data["outputs"]["result"]["value"])


def main(argv: list[str] | None = None) -> int:
    """Run the command and return the exit code."""
    try:
        args = build_parser().parse_args(argv)
    except SystemExit as exc:
        return int(exc.code) if isinstance(exc.code, int) else EXIT_OK
    try:
        if args.command == "batch":
            return _batch(args)
        data = _run(args)
    except ToolError as exc:
        print(json.dumps(exc.to_dict()) if args.json else f"{exc.error}: {exc.message}")
        if isinstance(exc, NotInstalledError):
            return EXIT_MISSING
        return EXIT_RANGE if exc.error == "LimitError" else EXIT_LIBRARY
    print(json.dumps(data) if args.json else _text(args.command, data))
    return EXIT_OK


def entry() -> None:
    """Console script entry point."""
    raise SystemExit(main())


if __name__ == "__main__":
    entry()
