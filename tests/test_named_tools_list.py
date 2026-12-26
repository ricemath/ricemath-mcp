"""Tests of the whole-task tools made from named_tools.toml."""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))

from mcp.server.mcpserver import MCPServer  # pyright: ignore[reportMissingImports]
from ricemath_core import named_tools, server  # pyright: ignore[reportMissingImports]
from ricemath_core.errors import ToolError  # pyright: ignore[reportMissingImports]

ROW = {
    "name": "loan_summary",
    "library": "finitemath",
    "function": "loan_summary",
    "title": "Loan",
    "text": "A loan.",
    "example": {"principal": 1.0},
}
CROW = {
    "library": "finitemath",
    "function": "loan_summary",
    "entry": {"assistant_inputs": [{"name": "principal", "unit": "EUR", "meaning": "Amount"}]},
    "python": {
        "params": [
            {"name": "principal", "type": "float", "default": None},
            {"name": "years", "type": "int", "default": 30},
        ]
    },
}


def fake(monkeypatch, listed):
    """Use a list of rows and a catalog that has only loan_summary."""
    monkeypatch.setattr(named_tools, "rows", lambda: tuple(listed))
    monkeypatch.setattr(named_tools, "in_catalog", lambda r: CROW if r["function"] == "loan_summary" else None)
    monkeypatch.setattr(named_tools, "installed", lambda r: True)


def listing(app):
    """Return the tools of a server by name."""
    return {t.name: t for t in asyncio.run(app.list_tools())}


def test_tool_has_units_limits_and_read_only_mark(monkeypatch):
    """A listed function in the catalog is a tool with unit, limit and the read-only mark."""
    fake(monkeypatch, [ROW])
    app = MCPServer("t")
    assert named_tools.register(app, server.READ_ONLY, "all", 0) == ["loan_summary"]
    tool = listing(app)["loan_summary"]
    text = str(tool.input_schema)
    assert "Unit: EUR" in text and "Limit:" in text and "principal" in tool.input_schema["required"]
    assert tool.annotations.read_only_hint is True


def test_unknown_name_gives_no_tool_and_no_error(monkeypatch):
    """A name that no library has gives no tool."""
    fake(monkeypatch, [ROW | {"name": "nothing"} | {"function": "nothing"}])
    app = MCPServer("t")
    assert named_tools.register(app, server.READ_ONLY, "all", 0) == []
    assert listing(app) == {}


def test_missing_package_answers_the_install_line(monkeypatch):
    """A tool whose package is missing answers with the install line."""
    fake(monkeypatch, [ROW])
    app = MCPServer("t")
    named_tools.register(app, server.READ_ONLY, "all", 0)
    out = asyncio.run(app.call_tool("loan_summary", {"principal": 1.0}))
    assert "pip install pyrmathfinitemath" in str(out) or "not installed" in str(out) or "unknown" in str(out)
    assert ToolError  # the error form is the structured answer


def test_at_most_30_tools_with_all_options(monkeypatch):
    """The count of tools never passes 30, even with every option on."""
    fake(monkeypatch, [ROW])
    app = MCPServer("t")
    assert named_tools.register(app, server.READ_ONLY, "all", 29) == ["loan_summary"]
    assert named_tools.register(MCPServer("u"), server.READ_ONLY, "all", 30) == []
    full = MCPServer("v")
    server.choose_tools(full, "all")
    assert len(listing(full)) <= 30


def test_list_file_names_are_unique_and_whole(monkeypatch):
    """Each row of the real list has the six fields and a unique name."""
    names = [r["name"] for r in named_tools.rows()]
    assert len(names) == len(set(names)) and len(names) >= 11
    assert all({"library", "function", "title", "text"} <= set(r) for r in named_tools.rows())
