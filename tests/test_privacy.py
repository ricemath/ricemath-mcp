"""Privacy proof: the normal start opens no network connection and reads no file outside the package.

A small wrapper runs the server in a child process. Before the server starts, the wrapper installs
an audit hook (sys.addaudithook) and replaces the socket functions with recorders that refuse.
Every record goes to a log file through os.write, so the recorder itself opens no file.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PAGE_FOLDERS = [ROOT / "docs", ROOT / "python"]
OLD_SENTENCES = ["sends no data anywhere", "reads no file by itself"]
PROTOCOL = "2026-07-28"
TIMEOUT = 60

# The wrapper runs in the child process. argv: log path, mode ("server" or "probe").
WRAPPER = r"""
import os, socket, sys, runpy
LOG = os.open(sys.argv[1], os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
MODE = sys.argv[2]

def record(kind, text):
    os.write(LOG, (kind + " " + text + "\n").encode("utf-8", "replace"))

def audit(event, args):
    if event == "open" and args and isinstance(args[0], str):
        record("OPEN", args[0])
    elif event in ("socket.connect", "socket.bind", "socket.sendto"):
        sock = args[0]
        if sock.family != socket.AF_UNIX:
            record("NET", event + " family=" + str(int(sock.family)) + " " + repr(args[1:]))
    elif event == "socket.getaddrinfo":
        record("NET", "socket.getaddrinfo " + repr(args[:2]))

sys.addaudithook(audit)

def refuse_factory(name):
    def refuse(self, *args, **kwargs):
        if self.family != socket.AF_UNIX:
            record("NET", name + " family=" + str(int(self.family)) + " " + repr(args))
            raise OSError("blocked by the privacy test")
        return original[name](self, *args, **kwargs)
    return refuse

original = {}
for name in ("connect", "connect_ex", "sendto", "bind"):
    original[name] = getattr(socket.socket, name)
    setattr(socket.socket, name, refuse_factory(name))

def refuse_getaddrinfo(*args, **kwargs):
    record("NET", "getaddrinfo " + repr(args[:2]))
    raise socket.gaierror("blocked by the privacy test")

socket.getaddrinfo = refuse_getaddrinfo

if MODE == "probe":
    try:
        socket.create_connection(("127.0.0.1", 9), timeout=1)
    except OSError:
        pass
else:
    sys.argv = ["ricemath-mcp"]
    runpy.run_module("ricemath_core.server", run_name="__main__", alter_sys=True)
"""


def read_log(path: Path) -> list[str]:
    """Return the log lines, or an empty list when nothing was written."""
    if not path.exists():
        return []
    return path.read_text(encoding="utf-8").splitlines()


def child_env() -> dict:
    """Return the environment for the child: the package on the path, no bytecode."""
    return os.environ | {"PYTHONPATH": str(ROOT / "python"), "PYTHONDONTWRITEBYTECODE": "1"}


def send(proc: subprocess.Popen, message: dict) -> dict:
    """Send one JSON line and return the answer with the same id (an empty dict for a notification)."""
    assert proc.stdin is not None and proc.stdout is not None
    proc.stdin.write(json.dumps(message) + "\n")
    proc.stdin.flush()
    if "id" not in message:
        return {}
    while True:
        line = proc.stdout.readline()
        assert line, "the server closed its output"
        answer = json.loads(line)
        if answer.get("id") == message["id"]:
            return answer


def run_session(tmp_path: Path) -> list[str]:
    """Start the server on stdio with no option, call five libraries, and return the log lines."""
    log = tmp_path / "record.log"
    proc = subprocess.Popen(
        [sys.executable, "-c", WRAPPER, str(log), "server"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
        env=child_env(),
    )
    try:
        init = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": PROTOCOL,
                "capabilities": {},
                "clientInfo": {"name": "privacy", "version": "1"},
            },
        }
        assert "error" not in send(proc, init)
        send(proc, {"jsonrpc": "2.0", "method": "notifications/initialized"})
        listing = send(proc, {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
        assert listing["result"]["tools"]
        calls = [
            ("convert_units", {"value": 30, "from_unit": "psi", "to_unit": "Pa"}),
            ("parse_unit", {"unit": "psi"}),
            ("check_dimensions", {"expression": "pressure * area"}),
            ("pi_groups", {"variables": ["velocity", "diameter", "viscosity", "density"]}),
            ("uncertainty_budget", {"value": 2.0, "uncertainty": 0.1}),
        ]
        for index, (name, arguments) in enumerate(calls, start=3):
            send(
                proc,
                {
                    "jsonrpc": "2.0",
                    "id": index,
                    "method": "tools/call",
                    "params": {"name": name, "arguments": arguments},
                },
            )
    finally:
        if proc.stdin is not None:
            proc.stdin.close()
        try:
            proc.wait(timeout=TIMEOUT)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
    return read_log(log)


def allowed_file(path: str) -> bool:
    """Return True when a file lies under the package or the Python installation."""
    if path in (os.devnull, "/dev/urandom"):
        # The mcp stdio code opens the null device to park stdin. The Python interpreter opens /dev/urandom
        # at startup. Both are devices: /dev/urandom gives random bytes and holds no data of the user.
        return True
    target = Path(path).resolve()
    names = [ROOT / "python", sys.prefix, sys.base_prefix, sys.exec_prefix]
    roots = [Path(name).resolve() for name in names]
    return any(target == root or root in target.parents for root in roots)


@pytest.fixture(scope="module")
def session_log(tmp_path_factory) -> list[str]:
    """Run one normal stdio session and share its log between the tests."""
    return run_session(tmp_path_factory.mktemp("privacy"))


def test_normal_start_records_no_network_call(session_log):
    """Five library tools run on stdio and the recorder finds no network call."""
    network = [line for line in session_log if line.startswith("NET ")]
    assert network == []


def test_normal_start_opens_no_file_outside_the_package(session_log):
    """Every file opened by the normal start lies under the package or the Python installation."""
    opened = [line[len("OPEN ") :] for line in session_log if line.startswith("OPEN ")]
    assert opened, "the recorder should see the imports of the server"
    outside = [path for path in opened if not allowed_file(path)]
    assert outside == []


def test_recorder_finds_a_network_call(tmp_path):
    """A deliberate connect to 127.0.0.1 is recorded, so the empty list above means something."""
    log = tmp_path / "probe.log"
    subprocess.run(
        [sys.executable, "-c", WRAPPER, str(log), "probe"],
        check=True,
        timeout=TIMEOUT,
        env=child_env(),
    )
    network = [line for line in read_log(log) if line.startswith("NET ")]
    assert any("127.0.0.1" in line for line in network)


def test_pages_do_not_keep_the_old_sentences():
    """No page under docs/ or python/ keeps the old sentence without the options."""
    found = []
    for folder in PAGE_FOLDERS:
        for page in folder.rglob("*.md"):
            text = page.read_text(encoding="utf-8")
            for sentence in OLD_SENTENCES:
                if sentence in text:
                    found.append(f"{page.relative_to(ROOT)}: {sentence}")
    assert found == []
