"""The client pages in docs/clients/ have every part, and their config blocks start the server."""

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
PAGES = ["claude-code", "claude-desktop", "openai-codex", "vs-code", "gemini-cli", "lm-studio", "cursor"]
PARTS = [
    "## What you need",
    "## The config",
    "## Check that it works",
    "## Example question",
    "## Remove it",
    "## What goes wrong often",
    "## What the server does",
]
FORM = ["--from", "ricemath-mcp", "ricemath-mcp"]
BLOCK = re.compile(r"```([^\n]*)\n(.*?)\n```", re.DOTALL)


def read(page: str) -> str:
    """Return the text of one page."""
    return (CLIENTS / f"{page}.md").read_text(encoding="utf-8")


def server_entry(info: str, body: str) -> dict:
    """Parse one json or toml config block and return the entry `ricemath`."""
    if info == "json":
        return json.loads(body)["mcpServers"]["ricemath"]
    return tomllib.loads(body)["mcp_servers"]["ricemath"]


def config_entries(page: str) -> list[dict]:
    """Return the `ricemath` entry of each config block (json or toml, not an answer) of a page."""
    return [server_entry(i.strip(), b) for i, b in BLOCK.findall(read(page)) if i.strip() in ("json", "toml")]


def page_answer(page: str) -> dict:
    """Return the JSON block `json answer` of a page."""
    found = [json.loads(b) for i, b in BLOCK.findall(read(page)) if i.strip() == "json answer"]
    assert len(found) == 1, page
    return found[0]


@pytest.mark.parametrize("page", PAGES)
def test_each_page_has_every_part(page):
    """Given a page, it has every part, the date of the facts and the sentence about what is not tried."""
    text = read(page)
    for part in PARTS:
        assert part in text, f"{page}: {part}"
    assert "2026-12-25" in text
    assert "Tried in the client: no. No person did it yet." in text
    assert "runs on your machine. It reads no file by itself" in text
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
