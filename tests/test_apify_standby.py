"""Hosted mode (apify_standby): start it as a process on a loopback port and talk to it."""

import http.client
import importlib
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python"))
from test_http import free_port


def _mod(name: str):
    """Import a ricemath_core module by name."""
    return importlib.import_module(f"ricemath_core.{name}")


calls, catalog, named_tools, server, withdrawn = (
    _mod(n) for n in ("calls", "catalog", "named_tools", "server", "withdrawn")
)
ToolError = _mod("errors").ToolError

HEADERS = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
ENV = os.environ | {"PYTHONPATH": str(ROOT / "python"), "PYTHONDONTWRITEBYTECODE": "1"}
FOREIGN = {"Host": "ricemath.example.apify.actor"}


def send(port: int, method: str, path: str, body: bytes | None = None, headers: dict | None = None):
    """Send one request and return status and body bytes."""
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=30)
    conn.request(method, path, body=body, headers=(HEADERS if body is not None else {}) | (headers or {}))
    r = conn.getresponse()
    data = r.read()
    conn.close()
    return r.status, data


def rpc(port: int, method: str, params: dict) -> dict:
    """Send one JSON-RPC request with a foreign Host header and return the answer."""
    msg = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
    status, data = send(port, "POST", "/mcp", json.dumps(msg).encode(), FOREIGN)
    assert status == 200, data
    return json.loads(data)


def call(port: int, name: str, arguments: dict):
    """Call a tool and return its answer as data."""
    result = rpc(port, "tools/call", {"name": name, "arguments": arguments})["result"]
    return result.get("structuredContent") or json.loads(result["content"][0]["text"])


def search_rows(port: int, arguments: dict) -> list:
    """Call search_functions and return its rows (one text block each)."""
    result = rpc(port, "tools/call", {"name": "search_functions", "arguments": arguments})["result"]
    return [json.loads(b["text"]) for b in result["content"]]


@pytest.fixture(scope="module")
def port(tmp_path_factory):
    """Start the hosted mode, with a SQLite source named in the environment, and stop it at the end."""
    p = free_port()
    db = tmp_path_factory.mktemp("db") / "x.db"
    db.write_bytes(b"")
    proc = subprocess.Popen(
        [sys.executable, "-m", "ricemath_core.apify_standby"],
        env=ENV | {"ACTOR_WEB_SERVER_PORT": str(p), "RICEMATH_SQLITE": f"x={db}", "RICEMATH_MONGODB_X": "mongodb://h"},
        stderr=subprocess.DEVNULL,
    )
    for _ in range(150):
        try:
            if send(p, "GET", "/")[0] == 200:
                break
        except OSError:
            time.sleep(0.2)
    else:
        proc.kill()
        pytest.fail("hosted server did not start")
    yield p
    proc.send_signal(signal.SIGTERM)
    proc.wait(timeout=20)


def test_probe_and_other_paths(port):
    """Given the hosted server, when GET / (also with the probe header), then 200 and the status text."""
    for headers in ({}, {"x-apify-container-server-readiness-probe": "1"}):
        status, data = send(port, "GET", "/", headers=headers)
        assert status == 200
        assert json.loads(data) == {"status": "ok", "server": "ricemath-mcp"}
    assert send(port, "GET", "/other")[0] == 404
    assert send(port, "GET", "/mcp/mcp")[0] == 404


def test_tools_list_foreign_host(port):
    """Given a foreign Host header, when tools/list, then general and whole-task tools and no database tool."""
    names = {t["name"] for t in rpc(port, "tools/list", {})["result"]["tools"]}
    assert set(server.GENERAL_TOOLS) <= names
    assert set(server.PRESENT_NAMED_TOOLS) <= names
    whole = {r["name"] for r in named_tools.active(True) if not _withdrawn(r)}
    assert whole <= names
    assert not [n for n in names if "sqlite" in n or "mongo" in n]
    assert not names & {"list_tables", "read_rows", "list_collections", "find_documents"}


def _withdrawn(row) -> bool:
    """Say whether a list row calls a function that the hosted mode refuses."""
    return (row["library"], row["function"]) == ("acoustics", "decay_time")


def test_whole_task_tool_of_withdrawn_function_not_registered():
    """Given a list row that calls a withdrawn function, when hosted, then it is not an active whole-task tool."""
    row = {"name": "t", "library": "acoustics", "function": "decay_time"}
    assert named_tools.active(False, [row]) == [row]
    withdrawn.set_hosted(True)
    try:
        assert named_tools.active(False, [row]) == []
    finally:
        withdrawn.set_hosted(False)


def test_search_and_call_match_local(port):
    """Given the hosted server, when one search and one call, then the answers are those of the local functions."""
    assert call(port, "convert_units", {"value": 30, "from_unit": "psi", "to_unit": "Pa"}) == __import__(
        "ricemath_core.measure", fromlist=["x"]
    ).convert_units(30, "psi", "Pa")
    rows = search_rows(port, {"query": "reynolds number"})
    assert rows == json.loads(json.dumps(catalog.search_functions("reynolds number")))


@pytest.mark.parametrize(
    ("library", "function", "inputs"),
    [
        ("acoustics", "decay_time", {}),
        ("gum", "score_class", {}),
        ("outdoor-sound", "attenuation_coefficient", {}),
        ("fluid-fittings", "cv_to_kv", {}),
        ("fluid-fittings", "mass_flow", {"meter": "VenturiNozzle"}),
    ],
)
def test_withdrawn_refused(port, library, function, inputs):
    """Given a withdrawn function, when describe, call or batch, then the structured error says withdrawn."""
    for name, args in (
        ("call_function", {"library": library, "function": function, "inputs": inputs}),
        ("batch_call", {"library": library, "function": function, "rows": [inputs]}),
    ):
        answer = call(port, name, args)
        answer = answer.get("results", [answer])[0] if "results" in answer else answer
        assert answer["error"] == "InputError"
        assert "withdrawn" in answer["message"]
    if function != "mass_flow":
        answer = call(port, "describe_function", {"library": library, "function": function})
        assert "withdrawn" in answer["message"]
        assert function not in [r["function"] for r in search_rows(port, {"query": function, "library": library})]


def test_bracketed_name_stays_available_for_other_device(port):
    """Given mass_flow, when describe, or called with another device, then it is not refused as withdrawn."""
    answer = call(port, "describe_function", {"library": "fluid-fittings", "function": "mass_flow"})
    assert "withdrawn" not in str(answer.get("message"))
    other = call(
        port, "call_function", {"library": "fluid-fittings", "function": "mass_flow", "inputs": {"meter": "Orifice"}}
    )
    assert "withdrawn" not in str(other.get("message"))


def test_body_over_1_mib(port):
    """Given a body over 1 MiB, when POST /mcp, then 413."""
    body = b'{"jsonrpc":"2.0","id":1,"method":"ping","params":{"x":"' + b"a" * 1100000 + b'"}}'
    assert send(port, "POST", "/mcp", body, FOREIGN)[0] == 413


def test_hosted_text(port):
    """Given the hosted server, when initialize, then the text has the hosted sentence, not the local one."""
    text = rpc(
        port,
        "initialize",
        {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}},
    )["result"]["instructions"]
    assert "Your numbers go to the server that runs this service. It stores none of them." in text
    assert "No data leaves the machine." not in text


def test_local_mode_unchanged():
    """Given the local module, then its text and tools are the old ones and withdrawn functions work as before."""
    assert server.INSTRUCTIONS.endswith("No data leaves the machine.")
    assert not withdrawn.is_hosted()
    withdrawn.check("acoustics", "decay_time")
    assert catalog.find_function("acoustics", "decay_time")["function"] == "decay_time"
    withdrawn.set_hosted(True)
    try:
        with pytest.raises(ToolError):
            calls.call_function("acoustics", "decay_time", {})
    finally:
        withdrawn.set_hosted(False)


def test_hosted_number_limit_and_smaller_tool_limit(port: int) -> None:
    """Given hosted calls, when a request or tool limit is exceeded, then its named error is returned."""
    answer = call(
        port,
        "call_function",
        {
            "library": "units-glue",
            "function": "convert_text",
            "inputs": {"values": [0] * 100001},
        },
    )
    assert answer["field"] == "arguments"
    assert answer["limit"] == {"name": "numbers", "max": 100000, "got": 100001}
    answer = call(
        port,
        "batch_call",
        {
            "library": "units-glue",
            "function": "convert_text",
            "rows": [{}] * 1001,
        },
    )
    assert answer["field"] == "rows"
    assert answer["limit"]["max"] == 1000
    assert "error" not in call(port, "convert_units", {"value": 1, "from_unit": "m", "to_unit": "m"})
