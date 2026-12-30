"""Release check: the version, the package README, the wheel files and server.json agree.

Run it from the repository root or from the gate. It reads files only and uses no network.
A failing check prints the file that is wrong and exits with 1.
"""

import json
import re
import sys
import tomllib
from fnmatch import fnmatch
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE_DIR = "python/ricemath_core"
# Files that the wheel must carry, found by the package-data rules.
REQUIRED_PACKAGE_FILES = ("pilot.json", "py.typed")
SCHEMA = "https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json"
MAX_DESCRIPTION = 100


def read_version_pyproject(root: Path) -> str:
    """Return the project version from python/pyproject.toml."""
    data = tomllib.loads((root / "python" / "pyproject.toml").read_text(encoding="utf-8"))
    return str(data["project"]["version"])


def read_version_init(root: Path) -> str:
    """Return __version__ from the package __init__ file."""
    text = (root / PACKAGE_DIR / "__init__.py").read_text(encoding="utf-8")
    match = re.search(r'^__version__ = "([^"]+)"', text, re.MULTILINE)
    return match.group(1) if match else ""


def read_version_server(root: Path) -> str:
    """Return the version in python/server.json."""
    data = json.loads((root / "python" / "server.json").read_text(encoding="utf-8"))
    return str(data.get("version", ""))


def check_versions(root: Path, expected: str) -> list[str]:
    """Return one problem for each file whose version differs from the expected one."""
    problems = []
    found = {
        "python/pyproject.toml": read_version_pyproject(root),
        f"{PACKAGE_DIR}/__init__.py": read_version_init(root),
        "python/server.json": read_version_server(root),
    }
    for name, version in found.items():
        if version != expected:
            problems.append(f"{name}: version {version!r} differs from {expected!r}")
    changelog = (root / "CHANGELOG.md").read_text(encoding="utf-8")
    if not re.search(rf"^## {re.escape(expected)}\s*$", changelog, re.MULTILINE):
        problems.append(f"CHANGELOG.md: no heading for version {expected!r}")
    return problems


def check_readme(root: Path) -> list[str]:
    """Return one problem for each link in the package README that needs the repository folder."""
    problems = []
    text = (root / "python" / "README.md").read_text(encoding="utf-8")
    for target in re.findall(r"\]\(([^)]+)\)", text):
        if target.startswith(("https://", "http://", "mailto:", "#")):
            continue
        problems.append(f"python/README.md: link {target!r} points into the repository folder")
    return problems


def package_rules(root: Path) -> list[str]:
    """Return the package-data patterns for ricemath_core from python/pyproject.toml."""
    data = tomllib.loads((root / "python" / "pyproject.toml").read_text(encoding="utf-8"))
    package_data = data.get("tool", {}).get("setuptools", {}).get("package-data", {})
    return [str(p) for p in package_data.get("ricemath_core", [])]


def check_wheel_files(root: Path) -> list[str]:
    """Return one problem for each required package file that the package-data rules do not include."""
    problems = []
    rules = package_rules(root)
    package = root / PACKAGE_DIR
    for name in REQUIRED_PACKAGE_FILES:
        if not (package / name).is_file():
            problems.append(f"{PACKAGE_DIR}/{name}: file is missing")
        elif not any(fnmatch(name, pattern) for pattern in rules):
            problems.append(f"python/pyproject.toml: package-data rules do not include {name}")
    return problems


def check_server_json(root: Path) -> list[str]:
    """Return one problem for each missing or wrong field in python/server.json."""
    problems = []
    path = root / "python" / "server.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    project = tomllib.loads((root / "python" / "pyproject.toml").read_text(encoding="utf-8"))
    name = project["project"]["name"]
    if data.get("$schema") != SCHEMA:
        problems.append("python/server.json: $schema is not the 2025-12-11 schema")
    if not str(data.get("name", "")).startswith("io.github."):
        problems.append("python/server.json: name must start with io.github.")
    description = str(data.get("description", ""))
    if not description or len(description) >= MAX_DESCRIPTION:
        problems.append(f"python/server.json: description must be 1 to {MAX_DESCRIPTION - 1} characters")
    packages = data.get("packages", [])
    remotes = data.get("remotes", [])
    if not packages and not remotes:
        problems.append("python/server.json: needs a packages entry or a remotes entry")
    elif packages and len(packages) != 1:
        problems.append("python/server.json: packages must have exactly one entry")
    elif packages:
        entry = packages[0]
        expected = {
            "registryType": "pypi",
            "registryBaseUrl": "https://pypi.org",
            "identifier": name,
            "version": data.get("version"),
            "transport": {"type": "stdio"},
        }
        for key, value in expected.items():
            if entry.get(key) != value:
                problems.append(f"python/server.json: packages[0].{key} is not {value!r}")
    problems += check_remotes(data)
    return problems


TOKEN_PATTERN = re.compile(r"apify_api_[A-Za-z0-9]{8,}|Bearer\s+[A-Za-z0-9._-]{16,}")
REAL_USER_URL = re.compile(r"https://(?!\{)[A-Za-z0-9-]+--ricemath-mcp")


def walk_strings(value: object, path: str) -> list[tuple[str, str]]:
    """Return (field path, text) for each string inside a JSON value."""
    found: list[tuple[str, str]] = []
    if isinstance(value, str):
        found.append((path, value))
    elif isinstance(value, dict):
        for key, item in value.items():
            found += walk_strings(item, f"{path}.{key}" if path else str(key))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            found += walk_strings(item, f"{path}[{index}]")
    return found


REMOTE_PREFIX = "python/server.json: remotes"


def check_remote_url(remote: dict, where: str) -> list[str]:
    """Return the problems of the type, the url and the variable of one remote."""
    problems = []
    if remote.get("type") != "streamable-http":
        problems.append(f"{where}.type is not 'streamable-http'")
    url = str(remote.get("url", ""))
    if not url.startswith("https://"):
        problems.append(f"{where}.url must start with https://")
    if "{apify_username}" not in url:
        problems.append(f"{where}.url must use the variable {{apify_username}}")
    elif "apify_username" not in remote.get("variables", {}):
        problems.append(f"{where}.variables.apify_username is missing")
    return problems


def check_remote_headers(remote: dict, where: str) -> list[str]:
    """Return the problems of the Authorization header of one remote."""
    problems = []
    for j, header in enumerate(remote.get("headers", [])):
        if header.get("name") != "Authorization":
            continue
        item = f"{where}.headers[{j}]"
        if not header.get("isRequired"):
            problems.append(f"{item}.isRequired is not true")
        if not header.get("isSecret"):
            problems.append(f"{item}.isSecret is not true")
        if header.get("value"):
            problems.append(f"{item}.value must not hold a value")
    return problems


def check_remotes(data: dict) -> list[str]:
    """Return one problem for each wrong hosted remote, and for each token-like or real user-name text."""
    problems = []
    remotes = data.get("remotes", [])
    if not isinstance(remotes, list):
        return [f"{REMOTE_PREFIX} must be a list"]
    for i, remote in enumerate(remotes):
        where = f"{REMOTE_PREFIX}[{i}]"
        problems += check_remote_url(remote, where)
        problems += check_remote_headers(remote, where)
    for path, text in walk_strings(remotes, "remotes"):
        if TOKEN_PATTERN.search(text):
            problems.append(f"python/server.json: {path} looks like a real token")
        if REAL_USER_URL.search(text):
            problems.append(f"python/server.json: {path} holds a real user name")
    return problems


def run_checks(root: Path = ROOT) -> list[str]:
    """Return every problem found in the release files."""
    expected = read_version_pyproject(root)
    problems = check_versions(root, expected)
    problems += check_readme(root)
    problems += check_wheel_files(root)
    problems += check_server_json(root)
    return problems


def main() -> int:
    """Print each problem and return 1, or print OK and return 0."""
    problems = run_checks(ROOT)
    for problem in problems:
        print(f"FAIL: {problem}")
    if problems:
        return 1
    print("RELEASE CHECK OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
