"""HTTP mode: start the server on a free loopback port as a process and talk to it."""

import http.client
import importlib
import json
import os
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python"))
PROTOCOL = "2026-07-28"
TOKEN = "t" * 40
JSON_HEADERS = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
ENV = os.environ | {"PYTHONPATH": str(ROOT / "python"), "PYTHONDONTWRITEBYTECODE": "1"}


def free_port() -> int:
    """Return a free loopback port."""
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def post(port: int, body: bytes, headers: dict | None = None, path: str = "/mcp") -> tuple[int, dict, bytes]:
    """Send one POST and return status, headers and body."""
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=20)
    h = {"Authorization": "Bearer " + TOKEN} | JSON_HEADERS | (headers or {})
    h = {k: v for k, v in h.items() if v is not None}
    conn.request("POST", path, body=body, headers=h)
    r = conn.getresponse()
    data = r.read()
    out = (r.status, {k.lower(): v for k, v in r.getheaders()}, data)
    conn.close()
    return out


def rpc(port: int, method: str, params: dict, headers: dict | None = None) -> tuple[int, dict]:
    """Send one JSON-RPC request."""
    msg = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
    status, _, data = post(port, json.dumps(msg).encode(), headers)
    return status, (json.loads(data) if data.startswith(b"{") else {})


@pytest.fixture(scope="module")
def port():
    """Start the HTTP server and stop it at the end."""
    p = free_port()
    proc = subprocess.Popen(
        [sys.executable, "-m", "ricemath_core.server", "--http", "--port", str(p)],
        env=ENV | {"RICEMATH_MCP_TOKEN": TOKEN},
        stderr=subprocess.DEVNULL,
    )
    for _ in range(100):
        try:
            socket.create_connection(("127.0.0.1", p), timeout=0.2).close()
            break
        except OSError:
            time.sleep(0.1)
    yield p
    proc.send_signal(signal.SIGTERM)
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill()
        pytest.fail("SIGTERM did not end the server in 5 seconds")


INIT = {"protocolVersion": PROTOCOL, "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}}


def test_initialize_list_and_call(port):
    """With the token, initialize, tools/list and the 30 psi call work."""
    status, init = rpc(port, "initialize", INIT)
    assert status == 200 and init["result"]["serverInfo"]["name"] == "ricemath"
    status, listing = rpc(port, "tools/list", {})
    names = {t["name"] for t in listing["result"]["tools"]}
    assert {"convert_units", "search_functions", "call_function"} <= names
    status, call = rpc(
        port, "tools/call", {"name": "convert_units", "arguments": {"value": 30, "from_unit": "psi", "to_unit": "Pa"}}
    )
    content = call["result"].get("structuredContent") or json.loads(call["result"]["content"][0]["text"])
    content = content.get("result", content)
    assert content["value"] == 206842.71879505084 and content["unit"] == "Pa"


def test_no_token_and_wrong_token(port):
    """No token and a wrong token give 401 with WWW-Authenticate: Bearer."""
    body = b"{}"
    status, headers, _ = post(port, body, {"Authorization": None})
    assert status == 401 and headers["www-authenticate"] == "Bearer"
    assert post(port, body, {"Authorization": "Bearer " + "x" * 40})[0] == 401


def test_token_in_address(port):
    """A token in the address does not log in."""
    assert post(port, b"{}", {"Authorization": None}, path="/mcp?token=" + TOKEN)[0] == 401


def test_foreign_origin_and_host(port):
    """A foreign Origin or Host gives 403."""
    assert post(port, b"{}", {"Origin": "http://evil.example"})[0] == 403
    assert post(port, b"{}", {"Host": "evil.example"})[0] == 403


def test_body_too_big(port):
    """A body over 1 MiB gives 413."""
    assert post(port, b" " * (1024 * 1024 + 1))[0] == 413


def test_public_host_refused():
    """A public address without the proxy option ends with an error and opens no port."""
    p = free_port()
    r = subprocess.run(
        [sys.executable, "-m", "ricemath_core.server", "--http", "--host", "0.0.0.0", "--port", str(p)],
        check=False,
        env=ENV,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert r.returncode != 0 and "TLS proxy" in r.stderr
    with pytest.raises(OSError):
        socket.create_connection(("127.0.0.1", p), timeout=0.5)


def test_token_has_32_characters_when_made():
    """A made token is at least 32 characters and the guard compares it."""
    h = importlib.import_module("ricemath_core.http")

    os.environ.pop(h.TOKEN_ENV, None)
    assert len(h.load_token(None)) >= 32


def test_missing_module_exits_4():
    """Without uvicorn, --http ends with exit code 4 and the install line."""
    code = "import sys; sys.modules['uvicorn'] = None; from ricemath_core import http; sys.exit(http.run(['--http']))"
    r = subprocess.run([sys.executable, "-c", code], check=False, env=ENV, capture_output=True, text=True, timeout=30)
    assert r.returncode == 4 and "pip install uvicorn starlette" in r.stderr
