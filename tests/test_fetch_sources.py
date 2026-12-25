"""Tests of tools/fetch_sources.py with a local HTTP server. No outside network."""

import hashlib
import importlib.util
import io
import json
import threading
import zipfile
from functools import partial
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    "fetch_sources", Path(__file__).resolve().parent.parent / "tools" / "fetch_sources.py"
)
assert SPEC is not None
assert SPEC.loader is not None
fetch = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(fetch)

STUB = b"def f(x: float) -> float: ...\nclass A:\n    def g(self) -> int: ...\n"


def make_wheel(files: dict[str, bytes]) -> bytes:
    """Build a wheel in memory."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        for name, data in files.items():
            zf.writestr(name, data)
    return buf.getvalue()


class Handler(BaseHTTPRequestHandler):
    """Serve the made JSON and wheels from a dict of path to bytes."""

    def __init__(self, routes, *args):
        self.routes = routes
        super().__init__(*args)

    def do_GET(self):  # noqa: N802  # vulture: ignore
        """Answer one GET."""
        body = self.routes.get(self.path)
        self.send_response(200 if body is not None else 404)
        self.end_headers()
        self.wfile.write(body or b"")

    def log_message(self, format, *args):  # noqa: A002  # vulture: ignore
        """Keep the test output quiet."""


def serve(routes):
    """Start the server on 127.0.0.1 and return it and its base address."""
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, routes))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_address[1]}"


def add_package(routes, base, package, files, sha=None):
    """Register the JSON and the wheel of one made package."""
    wheel = make_wheel(files)
    name = f"{package}-1.0-py3-none-any.whl"
    meta = {
        "urls": [
            {
                "packagetype": "bdist_wheel",
                "filename": name,
                "url": f"{base}/files/{name}",
                "size": len(wheel),
                "digests": {"sha256": sha or hashlib.sha256(wheel).hexdigest()},
            }
        ]
    }
    routes[f"/pypi/{package}/1.0/json"] = json.dumps(meta).encode()
    routes[f"/files/{name}"] = wheel


def run_tool(tmp_path, base, names, extra=()):
    """Write a config for the names and run the tool."""
    config = tmp_path / "libs.toml"
    config.write_text("".join(f'[{n}]\npackage = "pyrmath{n}"\nversion = "1.0"\ntitle = "T {n}"\n' for n in names))
    out = tmp_path / "out"
    code = fetch.main(["--config", str(config), "--out", str(out), "--base-url", base, *extra])
    return code, out


def test_right_case_and_equal_bytes(tmp_path):
    """Stubs, summaries and INDEX.json are written; a second run gives equal bytes."""
    routes: dict = {}
    server, base = serve(routes)
    add_package(routes, base, "pyrmathaa", {"pkg/__init__.pyi": STUB, "pkg/py.typed": b"", "pkg/x.py": b"1"})
    index = tmp_path / "index.json"
    entries = [
        {"library": "aa", "function": "f", "summary": "s", "group": "g", "page": "p"},
        {"library": "zz", "function": "h", "summary": "s", "group": "g", "page": "p"},
    ]
    index.write_text(json.dumps(entries))
    try:
        code, out = run_tool(tmp_path, base, ["aa"], ["--index", str(index)])
        assert code == 0
        first = {p.relative_to(out): p.read_bytes() for p in out.rglob("*") if p.is_file()}
        code, _ = run_tool(tmp_path, base, ["aa"], ["--index", str(index)])
    finally:
        server.shutdown()
    second = {p.relative_to(out): p.read_bytes() for p in out.rglob("*") if p.is_file()}
    assert code == 0 and first == second
    assert (out / "aa/stubs/pkg/__init__.pyi").read_bytes() == STUB
    assert not (out / "aa/stubs/pkg/x.py").exists()
    record = json.loads((out / "INDEX.json").read_text())["aa"]
    assert record["functions"] == 2 and record["summaries"] == 1 and len(record["sha256"]) == 64
    assert len(json.loads((out / "aa/summaries.json").read_text())) == 1


def test_bad_sha_bad_path_missing_stub_go_on(tmp_path, capsys):
    """Each bad library fails with code 1; the good one is still written."""
    routes: dict = {}
    server, base = serve(routes)
    add_package(routes, base, "pyrmathbad", {"p/__init__.pyi": STUB}, sha="0" * 64)
    add_package(routes, base, "pyrmathdots", {"p/__init__.pyi": STUB, "p/../../evil.pyi": STUB})
    add_package(routes, base, "pyrmathnostub", {"p/a.py": b"1"})
    add_package(routes, base, "pyrmathgood", {"p/__init__.pyi": STUB})
    try:
        code, out = run_tool(tmp_path, base, ["bad", "dots", "nostub", "good"])
    finally:
        server.shutdown()
    err = capsys.readouterr().err
    assert code == 1
    for name in ("bad", "dots", "nostub"):
        assert f"FAILED {name}" in err
        assert not (out / name).exists()
    assert (out / "good/stubs/p/__init__.pyi").exists()
    assert list(json.loads((out / "INDEX.json").read_text())) == ["good"]
    assert not (tmp_path / "evil.pyi").exists()


def test_list_and_only(tmp_path, capsys):
    """--list prints the packages and --only picks one library."""
    code, _ = run_tool(tmp_path, "http://127.0.0.1:1", ["aa", "bb"], ["--list", "--only", "bb"])
    out = capsys.readouterr().out
    assert code == 0 and "pyrmathbb" in out and "pyrmathaa" not in out
