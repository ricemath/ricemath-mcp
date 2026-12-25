"""Protocol test: start the server as a process and talk to it over stdio with a small script client."""

import glob
import importlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python"))

from ricemath_core.install import PACKAGES, install_line

PROTOCOL = "2026-07-28"
TIMEOUT = 30


def is_musl() -> bool:
    """Return True on a host with the musl C library (Alpine)."""
    return bool(glob.glob("/lib/ld-musl-*") or glob.glob("/usr/lib/ld-musl-*"))


def missing_packages() -> list[str]:
    """Return the pilot packages that cannot be imported."""
    missing = []
    for package in PACKAGES.values():
        try:
            importlib.import_module(package)
        except ImportError:
            missing.append(package)
    return missing


def skip_without_wheels() -> None:
    """On musl with no wheel, skip and name the install line and the host requirement."""
    missing = missing_packages()
    if missing and is_musl():
        lines = "; ".join(install_line(p) for p in missing)
        pytest.skip(f"host-requirements: Alpine (musl) has no wheel for {', '.join(missing)}; install line: {lines}")


class Client:
    """A script client: one JSON object per line, in and out."""

    def __init__(self, proc: subprocess.Popen) -> None:
        """Keep the process and a counter for request ids."""
        self.proc = proc
        self.next_id = 1

    def send(self, message: dict) -> None:
        """Write one message."""
        assert self.proc.stdin
        self.proc.stdin.write(json.dumps(message) + "\n")
        self.proc.stdin.flush()

    def request(self, method: str, params: dict | None = None) -> dict:
        """Send a request and return the answer with the same id."""
        ident = self.next_id
        self.next_id += 1
        self.send({"jsonrpc": "2.0", "id": ident, "method": method, "params": params or {}})
        while True:
            assert self.proc.stdout
            line = self.proc.stdout.readline()
            assert line, "the server closed its output"
            answer = json.loads(line)
            if answer.get("id") == ident:
                return answer


@pytest.fixture
def client():
    """Start the server as a subprocess and stop it at the end of the test."""
    skip_without_wheels()
    env = os.environ | {"PYTHONPATH": str(ROOT / "python")} | {"PYTHONDONTWRITEBYTECODE": "1"}
    proc = subprocess.Popen(
        [sys.executable, "-m", "ricemath_core.server"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
        env=env,
    )
    try:
        yield Client(proc)
    finally:
        if proc.stdin:
            proc.stdin.close()
        try:
            proc.wait(timeout=TIMEOUT)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()


def test_initialize_list_and_call(client):
    """initialize, tools/list and tools/call give valid answers; the 30 psi answer is returned."""
    init = client.request(
        "initialize",
        {"protocolVersion": PROTOCOL, "capabilities": {}, "clientInfo": {"name": "script", "version": "1"}},
    )
    assert init["jsonrpc"] == "2.0" and "error" not in init
    assert init["result"]["serverInfo"]["name"] == "ricemath" and "tools" in init["result"]["capabilities"]
    client.send({"jsonrpc": "2.0", "method": "notifications/initialized"})

    listing = client.request("tools/list")
    names = {tool["name"] for tool in listing["result"]["tools"]}
    wanted = {
        "search_functions",
        "describe_function",
        "call_function",
        "convert_units",
        "parse_unit",
        "check_dimensions",
        "pi_groups",
        "uncertainty_budget",
        "propagate_uncertainty",
    }
    assert wanted <= names
    assert all("inputSchema" in tool for tool in listing["result"]["tools"])

    call = client.request(
        "tools/call",
        {"name": "convert_units", "arguments": {"value": 30, "from_unit": "psi", "to_unit": "Pa"}},
    )
    assert "error" not in call and not call["result"].get("isError")
    content = call["result"].get("structuredContent") or json.loads(call["result"]["content"][0]["text"])
    content = content.get("result", content)
    assert content["value"] == 206842.71879505084 and content["unit"] == "Pa"


def test_error_answer_is_structured(client):
    """A dimension mismatch comes back as data with the field to_unit."""
    client.request(
        "initialize",
        {"protocolVersion": PROTOCOL, "capabilities": {}, "clientInfo": {"name": "script", "version": "1"}},
    )
    client.send({"jsonrpc": "2.0", "method": "notifications/initialized"})
    call = client.request(
        "tools/call", {"name": "convert_units", "arguments": {"value": 1, "from_unit": "m", "to_unit": "s"}}
    )
    content = call["result"].get("structuredContent") or json.loads(call["result"]["content"][0]["text"])
    content = content.get("result", content)
    assert content["error"] == "DimensionMismatchError" and content["field"] == "to_unit"


def test_musl_without_wheel_skips_with_install_line(monkeypatch):
    """Given Alpine (musl) and a missing wheel, the check skips and the reason has the install line."""
    monkeypatch.setattr(sys.modules[__name__], "is_musl", lambda: True)
    monkeypatch.setattr(sys.modules[__name__], "missing_packages", lambda: ["pyrmathgum"])
    with pytest.raises(pytest.skip.Exception) as info:
        skip_without_wheels()
    assert "pip install pyrmathgum" in str(info.value) and "host-requirements" in str(info.value)
