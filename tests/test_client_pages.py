"""The client pages in docs/clients/ have every part, and their config blocks start the server."""

import asyncio
import json
import os
import re
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_mcp_stdio import PROTOCOL, TIMEOUT, Client, skip_without_wheels

CLIENTS = Path(ROOT, "docs", "clients")
INDEX = ROOT / "docs" / "ai-assistants.md"
PAGES = [
    "claude-code",
    "claude-desktop",
    "openai-codex",
    "vs-code",
    "gemini-cli",
    "lm-studio",
    "cursor",
    "grok-bot",
    "hermes",
    "openclaw",
]
PARTS = [
    "## What you need",
    "## The config",
    "## Check that it works",
    "## Example question",
    "## Remove it",
    "## What goes wrong often",
    "## What the server does",
    "## Keep it small",
    "## Safety",
]
FORM = ["--from", "ricemath-mcp", "ricemath-mcp"]
FIVE = ["convert_units", "parse_unit", "check_dimensions", "pi_groups", "uncertainty_budget"]
CONFIG_INFO = ("json", "toml", "yaml", "connector")
BLOCK = re.compile(r"```([^\n]*)\n(.*?)\n```", re.DOTALL)
LOCAL_SENTENCE = "runs on your machine. With the normal start, the server reads no file of yours"
CLOUD_SENTENCE = "runs on the cloud computer of the bot and not on your machine"


def read(page: str) -> str:
    """Return the text of one page."""
    return (CLIENTS / f"{page}.md").read_text(encoding="utf-8")


def parse_value(value: str) -> object:
    """Return the value of a `key: value` line: a list in brackets, or one string without quotes."""
    if value.startswith("["):
        return [item.strip().strip('"') for item in value[1:-1].split(",") if item.strip()]
    return value.strip('"')


def parse_yaml(body: str) -> dict:
    """Read the small YAML of the pages: `key: value` lines, lists in brackets and nesting by indent."""
    root: dict = {}
    stack: list[tuple[int, dict]] = [(-1, root)]
    for raw in body.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip())
        key, _, value = raw.strip().partition(":")
        while stack[-1][0] >= indent:
            stack.pop()
        parent = stack[-1][1]
        if value.strip():
            parent[key] = parse_value(value.strip())
        else:
            parent[key] = {}
            stack.append((indent, parent[key]))
    return root


def server_entry(info: str, body: str) -> dict:
    """Parse one config block and return the entry `ricemath`. A connector block lists the fields itself."""
    if info == "json":
        data = json.loads(body)
        if "mcpServers" in data:
            return data["mcpServers"]["ricemath"]
        return data["mcp"]["servers"]["ricemath"]
    if info == "toml":
        return tomllib.loads(body)["mcp_servers"]["ricemath"]
    if info == "yaml":
        return parse_yaml(body)["mcp_servers"]["ricemath"]
    return parse_yaml(body)


def config_entries(page: str) -> list[dict]:
    """Return the `ricemath` entry of each config block of a page (not the answer block)."""
    return [server_entry(i.strip(), b) for i, b in BLOCK.findall(read(page)) if i.strip() in CONFIG_INFO]


def page_answer(page: str) -> dict:
    """Return the JSON block `json answer` of a page."""
    found = [json.loads(b) for i, b in BLOCK.findall(read(page)) if i.strip() == "json answer"]
    assert len(found) == 1, page
    return found[0]


def page_section(page: str, heading: str) -> str:
    """Return the text of one part of a page, up to the next part."""
    text = read(page)
    rest = text[text.index(heading) + len(heading) :]
    end = rest.find("\n## ")
    return rest if end < 0 else rest[:end]


def server_tool_names() -> set[str]:
    """Return the names of the tools that the server offers by default."""
    from ricemath_core import server  # pyright: ignore[reportMissingImports]

    return {tool.name for tool in asyncio.run(server.mcp.list_tools())}


@pytest.mark.parametrize("page", PAGES)
def test_each_page_has_every_part(page):
    """Given a page, it has every part, the date of the facts and the sentence about what is not tried."""
    text = read(page)
    for part in PARTS:
        assert part in text, f"{page}: {part}"
    assert "2026-12-25" in text
    assert "Tried in the client: no. No person did it yet." in text
    if page == "grok-bot":
        assert CLOUD_SENTENCE in text
    else:
        assert LOCAL_SENTENCE in text
        assert "uvx --from <folder>/python ricemath-mcp" in text
        assert "full path of `uvx`" in text and "not restarted" in text


def test_cursor_page_says_it_was_not_checked():
    """Given the Cursor page, it says that it was not checked on a page of the maker."""
    assert "not checked on a page of the maker" in read("cursor")
    assert ".cursor/mcp.json" in read("cursor")


def test_index_links_exist_and_table_is_honest():
    """Given docs/ai-assistants.md, each client link names a file, and no row is tried in the client."""
    text = INDEX.read_text(encoding="utf-8")
    assert "The client sections come later" not in text
    for page in PAGES:
        assert f"(clients/{page}.md)" in text
        assert (CLIENTS / f"{page}.md").is_file()
    rows = [line for line in text.splitlines() if "](clients/" in line]
    assert len(rows) == len(PAGES)
    assert all(row.rstrip().endswith("| yes | no |") for row in rows)


@pytest.mark.parametrize("page", PAGES)
def test_page_has_a_config_block_with_the_known_form(page):
    """Given a page, it has a config block, and each one names uvx with the published form."""
    entries = config_entries(page)
    assert entries, page
    for entry in entries:
        assert entry["command"] == "uvx" and entry["args"] == FORM


def test_vs_code_entry_has_type_and_tools():
    """Given the VS Code page, the entry has type stdio and all tools."""
    (entry,) = config_entries("vs-code")
    assert entry["type"] == "stdio" and entry["tools"] == ["*"]


def test_hermes_config_has_the_five_tools_and_the_reload():
    """Given the Hermes page, the config names the five tools, and the page says to reload with /reload mcp."""
    (entry,) = config_entries("hermes")
    assert entry["tools"]["include"] == FIVE
    assert "/reload mcp" in read("hermes")
    assert "mcp__ricemath__convert_units" in read("hermes")


def test_openclaw_command_and_stored_form_match():
    """Given the OpenClaw page, the add command has the same form as the stored entry."""
    assert "openclaw mcp add ricemath --command uvx --arg --from --arg ricemath-mcp --arg ricemath-mcp" in read(
        "openclaw"
    )
    assert "openclaw mcp doctor ricemath --probe" in read("openclaw")
    (entry,) = config_entries("openclaw")
    assert entry["command"] == "uvx" and entry["args"] == FORM


@pytest.mark.parametrize("page", PAGES)
def test_tool_names_on_the_page_exist_on_the_server(page):
    """Given the Keep it small part, when its tool names are compared with the server, then each name exists."""
    names = re.findall(r"`(?:mcp__ricemath__)?([a-z]+_[a-z_]+)`", page_section(page, "## Keep it small"))
    assert set(FIVE) <= set(names), page
    assert set(names) <= server_tool_names(), page


@pytest.mark.parametrize("page", PAGES)
def test_config_starts_the_server_and_answer_matches(page):
    """Given a config block, when its server is started, then convert_units gives the answer of the page."""
    skip_without_wheels()
    for entry in config_entries(page):
        command = [sys.executable, "-m", "ricemath_core.server"]  # replaces `uvx --from ricemath-mcp ricemath-mcp`
        assert entry["command"] == "uvx" and entry["args"] == FORM
        env = os.environ | {"PYTHONPATH": str(ROOT / "python"), "PYTHONDONTWRITEBYTECODE": "1"}
        proc = subprocess.Popen(
            command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, env=env
        )
        try:
            client = Client(proc)
            init = client.request(
                "initialize",
                {"protocolVersion": PROTOCOL, "capabilities": {}, "clientInfo": {"name": "script", "version": "1"}},
            )
            assert "error" not in init
            client.send({"jsonrpc": "2.0", "method": "notifications/initialized"})
            call = client.request(
                "tools/call",
                {"name": "convert_units", "arguments": {"value": 30, "from_unit": "psi", "to_unit": "Pa"}},
            )
            content = call["result"].get("structuredContent") or json.loads(call["result"]["content"][0]["text"])
            assert content.get("result", content) == page_answer(page)
        finally:
            if proc.stdin:
                proc.stdin.close()
            try:
                proc.wait(timeout=TIMEOUT)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
