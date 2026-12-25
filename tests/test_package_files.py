"""The installed package carries its catalog file, its data files and its version."""

import json
import os
import shutil
import subprocess
import sys
import tomllib
from fnmatch import fnmatch
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python"))

from test_gen_catalog import PILOT, gen  # noqa: E402
from test_mcp_stdio import PROTOCOL, TIMEOUT, Client  # noqa: E402

import ricemath_core  # noqa: E402

PKG = ROOT / "python" / "ricemath_core"
CATALOG = ROOT / "catalog" / "pilot.json"
PACKAGE_CATALOG = PKG / "pilot.json"


def copy_package(tmp_path: Path) -> tuple[Path, Path]:
    """Copy only the package folder to a site folder; return it and an empty working folder outside the repository."""
    site = tmp_path / "site"
    shutil.copytree(PKG, site / "ricemath_core", ignore=shutil.ignore_patterns("__pycache__"))
    work = tmp_path / "work"
    work.mkdir()
    return site, work


def run_env(site: Path) -> dict:
    """Return the environment that imports ricemath_core from the copy only."""
    return os.environ | {"PYTHONPATH": str(site), "PYTHONDONTWRITEBYTECODE": "1"}


def test_catalog_read_from_copy_has_all_entries(tmp_path):
    """Given a copy of the package folder, when the catalog is read, then it has all entries of catalog/pilot.json."""
    site, work = copy_package(tmp_path)
    expected = len(json.loads(CATALOG.read_text(encoding="utf-8")))
    code = "from ricemath_core import catalog; print(len(catalog.entries()))"
    done = subprocess.run(
        [sys.executable, "-c", code],
        cwd=work,
        env=run_env(site),
        capture_output=True,
        text=True,
        timeout=TIMEOUT,
        check=False,
    )
    assert done.returncode == 0, done.stderr
    assert int(done.stdout.strip()) == expected


def test_server_from_copy_answers_search_with_a_list(tmp_path):
    """Given that copy, when the server starts and a client calls search_functions, then the answer is a list."""
    site, work = copy_package(tmp_path)
    proc = subprocess.Popen(
        [sys.executable, "-m", "ricemath_core.server"],
        cwd=work,
        env=run_env(site),
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
    )
    client = Client(proc)
    try:
        init = client.request(
            "initialize",
            {"protocolVersion": PROTOCOL, "capabilities": {}, "clientInfo": {"name": "script", "version": "1"}},
        )
        assert "error" not in init
        client.send({"jsonrpc": "2.0", "method": "notifications/initialized"})
        call = client.request(
            "tools/call", {"name": "search_functions", "arguments": {"query": "convert"}}
        )
        assert "error" not in call and not call["result"].get("isError")
        content = call["result"].get("structuredContent") or json.loads(call["result"]["content"][0]["text"])
        assert isinstance(content.get("result", content), list)
    finally:
        if proc.stdin:
            proc.stdin.close()
        try:
            proc.wait(timeout=TIMEOUT)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()


def test_changed_byte_in_repository_catalog_fails_check(tmp_path):
    """Given a changed byte in the repository catalog, when the check runs, then it fails with regenerate catalog."""
    changed = tmp_path / "pilot.json"
    changed.write_bytes(CATALOG.read_bytes().replace(b"[", b"[ ", 1))
    assert gen.check(PILOT, changed, PACKAGE_CATALOG) == "regenerate catalog"


def test_changed_byte_in_package_catalog_fails_check(tmp_path):
    """Given a changed byte in the package copy of the catalog, when the check runs, then it fails with regenerate catalog."""
    changed = tmp_path / "pilot.json"
    changed.write_bytes(PACKAGE_CATALOG.read_bytes().replace(b"[", b"[ ", 1))
    assert gen.check(PILOT, CATALOG, changed) == "regenerate catalog"


def test_package_catalog_is_the_same_bytes_as_repository_catalog():
    """The two catalog files hold the same bytes."""
    assert PACKAGE_CATALOG.read_bytes() == CATALOG.read_bytes()


def test_every_data_file_of_the_package_matches_a_pattern():
    """Given a data file in the package folder, when no package-data pattern matches it, then one test fails."""
    config = tomllib.loads((ROOT / "python" / "pyproject.toml").read_text(encoding="utf-8"))
    patterns = config["tool"]["setuptools"]["package-data"]["ricemath_core"]
    assert (PKG / "py.typed").is_file()
    data = [p.name for p in PKG.iterdir() if p.is_file() and p.suffix != ".py"]
    unmatched = [name for name in data if not any(fnmatch(name, pattern) for pattern in patterns)]
    assert unmatched == []


def test_package_version_equals_pyproject_version():
    """The version in the package equals the version in python/pyproject.toml."""
    config = tomllib.loads((ROOT / "python" / "pyproject.toml").read_text(encoding="utf-8"))
    assert ricemath_core.__version__ == config["project"]["version"]
