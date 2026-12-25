"""Write llms.txt from catalog/pilot.json: a header, then one line for each library.

Usage: gen_llms.py [--check]. With --check the text is built in memory and compared with llms.txt.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CATALOG = ROOT / "catalog" / "pilot.json"
LLMS = ROOT / "docs" / "llms.txt"
LLMS_FULL = ROOT / "docs" / "llms-full.txt"
DRIFT_MESSAGE = "regenerate llms.txt"


def render(catalog: Path = CATALOG) -> str:
    """Return the text of llms.txt for a catalog file."""
    entries = json.loads(catalog.read_text(encoding="utf-8"))
    libraries: dict[str, list[str]] = {}
    for entry in entries:
        libraries.setdefault(entry["library"], []).extend(entry["functions"])
    lines = ["# ricemath-mcp", "", "> Exact math libraries for AI assistants. Install: uvx ricemath-mcp", ""]
    for library in sorted(libraries):
        names = sorted(libraries[library])
        lines.append(f"- [{library}](https://ricemath.com/{library}/): {len(names)} functions: {', '.join(names)}")
    return "\n".join(lines) + "\n"


def render_full() -> str:
    """Return the text of llms-full.txt: one line for each function."""
    from ricemath_core import catalog

    lines = ["# ricemath-mcp: all functions", ""]
    for row in catalog.index():
        lines.append(f"## {row['library']} ({row['package']} {row['version']})")
        for entry in catalog.library_entries(row["library"]):
            for name in entry["functions"]:
                lines.append(f"- {name}: {entry['summary']}")
    return "\n".join(lines) + "\n"


def check(catalog: Path = CATALOG, llms: Path = LLMS) -> str | None:
    """Return None when llms.txt matches the catalog, or the failure message."""
    current = llms.read_text(encoding="utf-8") if llms.is_file() else None
    return None if current == render(catalog) else DRIFT_MESSAGE


def main(argv: list[str]) -> int:
    """Write llms.txt, or check it with --check."""
    if "--check" in argv:
        message = check()
        full = LLMS_FULL.read_text(encoding="utf-8") if LLMS_FULL.is_file() else None
        if full != render_full():
            message = message or DRIFT_MESSAGE
        if message:
            print(message)
            return 1
        return 0
    LLMS.write_text(render(), encoding="utf-8")
    LLMS_FULL.write_text(render_full(), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
