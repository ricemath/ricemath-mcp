"""The start on the platform: with APIFY_IS_AT_HOME=1 the server must come up and list its tools."""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

PACKAGE = Path(__file__).resolve().parents[1] / "python"
FAKE_APIFY = """
class _Actor:
    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False


Actor = _Actor()
"""


def _free_port() -> int:
    """Return a port that is free now."""
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def test_server_starts_inside_the_platform_actor(tmp_path: Path) -> None:
    """The real main() with the platform variable set answers the probe and tools/list."""
    pytest.importorskip("uvicorn")
    (tmp_path / "apify.py").write_text(FAKE_APIFY)
    port = _free_port()
    env = {
        **os.environ,
        "APIFY_IS_AT_HOME": "1",
        "ACTOR_WEB_SERVER_PORT": str(port),
        "PYTHONPATH": os.pathsep.join([str(tmp_path), str(PACKAGE)]),
    }
    env.pop("RICEMATH_CHARGE", None)
    log = tmp_path / "server.log"
    with log.open("w") as out:
        server = subprocess.Popen(
            [sys.executable, "-m", "ricemath_core.apify_standby"], env=env, stdout=out, stderr=subprocess.STDOUT
        )
    try:
        base = f"http://127.0.0.1:{port}"
        deadline = time.monotonic() + 40
        while True:
            assert server.poll() is None, log.read_text()
            assert time.monotonic() < deadline, log.read_text()
            try:
                with urllib.request.urlopen(base + "/", timeout=5) as reply:
                    assert json.load(reply)["status"] == "ok"
                break
            except (urllib.error.URLError, ConnectionError):
                time.sleep(0.2)
        body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}).encode()
        headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
        with urllib.request.urlopen(urllib.request.Request(base + "/mcp", body, headers), timeout=20) as reply:
            names = {tool["name"] for tool in json.load(reply)["result"]["tools"]}
        assert {"call_function", "convert_units", "search_functions"} <= names
    finally:
        server.terminate()
        try:
            server.wait(timeout=10)
        except subprocess.TimeoutExpired:
            server.kill()
            server.wait()
