"""Write the catalog of the four pilot libraries from their pinned specification files and stubs.

Usage: gen_catalog.py [--check]. Without a flag the file catalog/pilot.json is written.
With --check the catalog is built in memory and compared with the file; a difference fails.
The run is offline. Nothing is guessed: a value the source does not give is null.
"""

import ast
import json
import re
import sys
from operator import itemgetter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PILOT = ROOT / "tests" / "fixtures" / "pilot"
CATALOG = ROOT / "catalog" / "pilot.json"
PACKAGE_CATALOG = ROOT / "python" / "ricemath_core" / "pilot.json"
LIBRARIES = ["dimensional", "gum", "uncertain", "units-glue"]
CATALOG_VERSION = 1
DRIFT_MESSAGE = "regenerate catalog"


def parse_flow_list(text: str) -> list[str]:
    """Return the items of a one-line list such as `[a, b]`."""
    inner = text.strip()[1:-1]
    return [item.strip().strip("\"'") for item in inner.split(",") if item.strip()]


def parse_spec(text: str) -> dict:
    """Read the top-level keys of a specification file: scalars, one-line lists and `|` blocks."""
    out: dict = {}
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        match = re.match(r"^([a-z_]+):\s*(.*)$", lines[i])
        i += 1
        if not match:
            continue
        key, value = match.group(1), match.group(2).strip()
        if value == "|":
            block = []
            while i < len(lines) and (lines[i].startswith(" ") or not lines[i].strip()):
                block.append(lines[i].strip())
                i += 1
            out[key] = [line for line in block if line]
        elif value.startswith("["):
            out[key] = parse_flow_list(value)
        elif value[:1] in "\"'" and value[-1:] == value[:1] and len(value) > 1:
            out[key] = value[1:-1]
        elif value:
            out[key] = value
    return out


def spec_entry(library: str, path: Path) -> dict:
    """Build the entry of one specification file."""
    spec = parse_spec(path.read_text(encoding="utf-8"))
    return {
        "catalog_version": CATALOG_VERSION,
        "library": library,
        "kind": "spec",
        "name": spec.get("name"),
        "module": spec.get("module"),
        "status": spec.get("status"),
        "functions": spec.get("functions", []),
        "summary": spec.get("summary"),
        "signatures": spec.get("signatures", []),
        "types": spec.get("types", []),
        "unit": spec.get("unit"),
        "errors": [],
        "spec_path": f"spec/{library}/{path.name}",
    }


def stub_entries(library: str, stub: Path) -> list[dict]:
    """Build one entry for each public module-level function of a `.pyi` file."""
    tree = ast.parse(stub.read_text(encoding="utf-8"))
    errors = sorted(node.name for node in tree.body if isinstance(node, ast.ClassDef) and node.name.endswith("Error"))
    entries = []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and not node.name.startswith("_"):
            args = ast.unparse(node.args)
            entries.append(
                {
                    "catalog_version": CATALOG_VERSION,
                    "library": library,
                    "kind": "stub",
                    "name": node.name,
                    "module": None,
                    "status": None,
                    "functions": [node.name],
                    "summary": None,
                    "signatures": [
                        f"def {node.name}({args}) -> {ast.unparse(node.returns) if node.returns else 'None'}"
                    ],
                    "types": [],
                    "unit": None,
                    "errors": errors,
                    "spec_path": None,
                }
            )
    return entries


def build_entries(pilot: Path = PILOT) -> list[dict]:
    """Return all entries, sorted by (library, name)."""
    entries: list[dict] = []
    for library in LIBRARIES:
        spec_dir = pilot / library / "spec"
        if spec_dir.is_dir():
            entries += [spec_entry(library, p) for p in sorted(spec_dir.glob("*.yaml"))]
        else:
            entries += stub_entries(library, pilot / library / "stubs" / "__init__.pyi")
    return sorted(entries, key=itemgetter("library", "name"))


def count_sources(pilot: Path = PILOT) -> int:
    """Count the spec files plus the public functions of the stub-only libraries."""
    total = 0
    for library in LIBRARIES:
        spec_dir = pilot / library / "spec"
        if spec_dir.is_dir():
            total += len(list(spec_dir.glob("*.yaml")))
        else:
            total += len(stub_entries(library, pilot / library / "stubs" / "__init__.pyi"))
    return total


def render(pilot: Path = PILOT) -> str:
    """Return the text of the catalog file."""
    return json.dumps(build_entries(pilot), indent=2, ensure_ascii=False) + "\n"


def check(pilot: Path = PILOT, catalog: Path = CATALOG, package: Path = PACKAGE_CATALOG) -> str | None:
    """Return None when both catalog files match the sources, or the failure message."""
    text = render(pilot)
    for path in (catalog, package):
        if not path.is_file() or path.read_text(encoding="utf-8") != text:
            return DRIFT_MESSAGE
    return None


def main(argv: list[str]) -> int:
    """Write the catalog, or check it with --check."""
    if "--check" in argv:
        message = check()
        if message:
            print(message)
            return 1
        return 0
    text = render()
    for path in (CATALOG, PACKAGE_CATALOG):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
