"""The release check finds a wrong version and the server.json fields. It reads files only."""

import importlib.util
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = [
    "python/pyproject.toml",
    "python/ricemath_core/__init__.py",
    "python/server.json",
    "python/README.md",
    "python/ricemath_core/pilot.json",
    "python/ricemath_core/py.typed",
    "CHANGELOG.md",
]


def load_check():
    """Load tools/check_release.py as a module."""
    spec = importlib.util.spec_from_file_location("check_release", ROOT / "tools" / "check_release.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def copy_release_files(tmp_path: Path) -> Path:
    """Copy the release files into tmp_path and return that folder as a root."""
    for name in FILES:
        target = tmp_path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / name, target)
    return tmp_path


def test_repository_release_files_pass():
    """Given the head, when the release check runs, then it reports no problem."""
    assert load_check().run_checks(ROOT) == []


def test_one_file_with_another_version_fails_and_names_the_file(tmp_path):
    """Given one file with another version, when the check runs, then it fails and names the file."""
    check = load_check()
    root = copy_release_files(tmp_path)
    server = root / "python" / "server.json"
    data = json.loads(server.read_text(encoding="utf-8"))
    data["version"] = "9.9.9"
    server.write_text(json.dumps(data), encoding="utf-8")
    problems = check.run_checks(root)
    assert problems
    assert any("python/server.json" in problem for problem in problems)


def test_changelog_without_version_heading_fails(tmp_path):
    """Given a CHANGELOG with no heading for the version, when the check runs, then it names CHANGELOG.md."""
    check = load_check()
    root = copy_release_files(tmp_path)
    (root / "CHANGELOG.md").write_text("# Changelog\n\n## Unreleased\n", encoding="utf-8")
    problems = check.run_checks(root)
    assert any("CHANGELOG.md" in problem for problem in problems)


def test_readme_link_into_repository_fails(tmp_path):
    """Given a README link to a file outside the package, when the check runs, then it names the README."""
    check = load_check()
    root = copy_release_files(tmp_path)
    readme = root / "python" / "README.md"
    readme.write_text("See [the page](../docs/ai-assistants.md).\n", encoding="utf-8")
    problems = check.run_checks(root)
    assert any("python/README.md" in problem for problem in problems)


def test_missing_catalog_in_package_data_fails(tmp_path):
    """Given a package-data rule that leaves out the catalog, when the check runs, then it names pyproject."""
    check = load_check()
    root = copy_release_files(tmp_path)
    pyproject = root / "python" / "pyproject.toml"
    text = pyproject.read_text(encoding="utf-8")
    pyproject.write_text(
        text.replace('["*.json", "*.toml", "py.typed", "catalog/*.json"]', '["py.typed"]'),
        encoding="utf-8",
    )
    problems = check.run_checks(root)
    assert any("pilot.json" in problem and "python/pyproject.toml" in problem for problem in problems)


def test_server_json_fields_match_the_package():
    """Given server.json, when the test reads it, then it has each field of the list and the package name."""
    data = json.loads((ROOT / "python" / "server.json").read_text(encoding="utf-8"))
    assert data["$schema"] == "https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json"
    assert data["name"] == "io.github.ricemath/ricemath-mcp"
    assert 0 < len(data["description"]) < 100
    assert data["version"]
    assert len(data["packages"]) == 1
    entry = data["packages"][0]
    assert entry["registryType"] == "pypi"
    assert entry["registryBaseUrl"] == "https://pypi.org"
    assert entry["identifier"] == "ricemath-mcp"
    assert entry["version"] == data["version"]
    assert entry["transport"] == {"type": "stdio"}
