"""Write skills/ricemath/reference/<library>.md from catalog/pilot.json: name, one line, inputs.

Usage: gen_skill.py [--check]. With --check the files are built in memory and compared with the files on disk.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CATALOG = ROOT / "catalog" / "pilot.json"
OUT = ROOT / "skills" / "ricemath" / "reference"
DRIFT_MESSAGE = "the skill reference files differ from the catalog: run python tools/gen_skill.py to repair them"


def render(catalog: Path = CATALOG) -> dict[str, str]:
    """Return the text of each reference file, keyed by file name."""
    entries = json.loads(catalog.read_text(encoding="utf-8"))
    libraries: dict[str, dict[str, tuple[str, str]]] = {}
    for entry in entries:
        python = entry.get("python") or {}
        for name in entry["functions"]:
            params = (python.get(name) or {}).get("params")
            inputs = "see describe" if params is None else ", ".join(p["name"] for p in params) or "none"
            libraries.setdefault(entry["library"], {})[name] = (entry["summary"] or "no summary in the catalog", inputs)
    files = {}
    for library in sorted(libraries):
        lines = [f"# {library}", "", "Made by tools/gen_skill.py. Do not edit.", ""]
        for name in sorted(libraries[library]):
            summary, inputs = libraries[library][name]
            lines.append(f"- `{library}.{name}`: {summary.rstrip('.')}. Inputs: {inputs}.")
        files[f"{library}.md"] = "\n".join(lines) + "\n"
    return files


def check(catalog: Path = CATALOG, out: Path = OUT) -> str | None:
    """Return None when the files match the catalog, or the failure message."""
    wanted = render(catalog)
    have = {p.name for p in out.glob("*.md")} if out.is_dir() else set()
    if have != set(wanted):
        return DRIFT_MESSAGE
    for name, text in wanted.items():
        if (out / name).read_text(encoding="utf-8") != text:
            return DRIFT_MESSAGE
    return None


def main(argv: list[str]) -> int:
    """Write the files, or check them with --check."""
    if "--check" in argv:
        message = check()
        if message:
            print(message)
            return 1
        return 0
    OUT.mkdir(parents=True, exist_ok=True)
    for name, text in render().items():
        (OUT / name).write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
