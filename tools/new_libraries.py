"""Find new or newer ricemath libraries on PyPI and put them in the server list.

Usage: new_libraries.py [--names FILE] [--write] [--report FILE] [--base-url URL]
Without --write the tool only prints a report. It needs the network (the gate never runs it).
It reads the package names that start with `pyrmath` from the PyPI simple index (one read), or from FILE
(one name per line). It asks `<base-url>/pypi/<package>/json` for each name. It lists the packages that are
not in tools/libraries.toml and the packages with a newer version. It leaves out yanked releases, and each
package whose repository is not under https://github.com/ricemath/.
With --write it changes tools/libraries.toml and the pins of the extra `all` in python/pyproject.toml, runs
tools/fetch_sources.py for each changed library, runs the generators, and sets the numbers of libraries and
functions in the pages and the tests (see NUMBER_PLACES). A library with 0 callable functions is not added.
A second run with the same input gives the same bytes. Standard library only.
"""

import argparse
import json
import operator
import re
import subprocess
import sys
import tomllib
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PREFIX = "pyrmath"
BASE_URL = "https://pypi.org"
OWNER_URL = "https://github.com/ricemath/"
SIMPLE_ACCEPT = "application/vnd.pypi.simple.v1+json"
MAX_BYTES = 64 * 1024 * 1024
VERSION = re.compile(r"^\d+(\.\d+)*$")
NAME = re.compile(r"^pyrmath[a-z0-9]+$")
# Packages whose PyPI page has no repository address. Accepted only when the page has no address at all.
TRUSTED_NAMES = frozenset(
    "pyrmath" + n
    for n in (
        "combinatorics",
        "czt",
        "fftlog",
        "hepspectral",
        "linalgsmall",
        "nufft",
        "numconv",
        "rounding",
        "spectralcore",
        "spectralest",
        "xprecfft",
    )
)

# One place for the numbers: (file, pattern, template). Group names: libs, funcs, local, hosted, other.
# The tool writes these places; the tests read the same pages.
NUMBER_PLACES = (
    (
        "README.md",
        r"covers \d+ libraries with \d+ mathematical functions\. An assistant can call \d+ of them\. The other \d+ can",
        (
            "covers {libs} libraries with {funcs} mathematical functions. An assistant can call {local} of them. "
            "The other {other_local} can"
        ),
    ),
    (
        "python/README.md",
        r"covers \d+ libraries with \d+ mathematical functions\. An assistant can call \d+ of them\. The other \d+ can",
        (
            "covers {libs} libraries with {funcs} mathematical functions. An assistant can call {local} of them. "
            "The other {other_local} can"
        ),
    ),
    (
        ".actor/actor.json",
        r"MCP server for \d+ libraries\. An assistant can call \d+ of the \d+ mathematical functions\. The other \d+ can",
        (
            "MCP server for {libs} libraries. An assistant can call {hosted} of the {funcs} mathematical functions. "
            "The other {other_hosted} can"
        ),
    ),
    (
        ".actor/README.md",
        r"has \d+ libraries with \d+ functions\. An assistant can call \d+ of them\. It can search and describe the other \d+,",
        (
            "has {libs} libraries with {funcs} functions. An assistant can call {hosted} of them. "
            "It can search and describe the other {other_hosted},"
        ),
    ),
    (
        "docs/apify-readme-short.md",
        r"has \d+ libraries with \d+ functions\. An assistant can call \d+ of them\. It can search and describe the other \d+,",
        (
            "has {libs} libraries with {funcs} functions. An assistant can call {hosted} of them. "
            "It can search and describe the other {other_hosted},"
        ),
    ),
    ("tests/test_callable_counts.py", r"assert total == \d+", "assert total == {funcs}"),
)


class ToolError(Exception):
    """A failure that stops the tool with a message."""


def fetch_bytes(url: str, accept: str | None = None) -> bytes:
    """Return the body of a URL (at most MAX_BYTES). Raise OSError when it fails."""
    if not url.startswith(("https://", "http://127.0.0.1")):
        raise OSError(f"refused address: {url}")
    request = urllib.request.Request(url, headers={"Accept": accept} if accept else {})
    with urllib.request.urlopen(request, timeout=30) as answer:
        data = answer.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise OSError("answer too large")
    return data


def read_index_names(base: str) -> list[str]:
    """Read the simple index one time and return the package names that start with pyrmath."""
    data = json.loads(fetch_bytes(f"{base}/simple/", SIMPLE_ACCEPT))
    return sorted({p["name"] for p in data.get("projects", []) if p["name"].startswith(PREFIX)})


def read_names_file(path: Path) -> list[str]:
    """Read package names from a file, one per line."""
    lines = (line.strip() for line in path.read_text(encoding="utf-8").splitlines())
    return sorted({line for line in lines if line and not line.startswith("#")})


def version_key(text: str) -> tuple[int, ...]:
    """Return a sortable key of a plain numeric version."""
    return tuple(int(part) for part in text.split("."))


def newest_release(meta: dict) -> str | None:
    """Return the newest plain version that has at least one file and no yanked file, or None."""
    best = None
    for version, files in (meta.get("releases") or {}).items():
        if not VERSION.match(version) or not files or any(f.get("yanked") for f in files):
            continue
        if best is None or version_key(version) > version_key(best):
            best = version
    return best


def repository_check(name: str, meta: dict) -> str | None:
    """Return None when the package may be listed, else the reason it is left out.

    A repository link outside https://github.com/ricemath/ always leaves the package out, also for a
    name in TRUSTED_NAMES. A package with no repository link at all is accepted only when its name is in TRUSTED_NAMES.
    """
    info = meta.get("info") or {}
    links = [info.get("home_page"), *(info.get("project_urls") or {}).values()]
    addresses = [u.strip() for u in links if isinstance(u, str) and u.strip()]
    if not addresses:
        if name in TRUSTED_NAMES:
            return None
        return "no repository address and not in TRUSTED_NAMES"
    if any(u.lower().startswith(OWNER_URL) for u in addresses):
        return None
    return "repository is not under github.com/ricemath"


def load_config(path: Path) -> dict[str, dict]:
    """Return the tables of libraries.toml."""
    return tomllib.loads(path.read_text(encoding="utf-8"))


def inspect(names: list[str], config: dict[str, dict], base: str) -> dict:
    """Ask PyPI about each name and return {"new": [...], "newer": [...], "left_out": [...], "no_answer": [...]}."""
    known = {row["package"]: key for key, row in config.items()}
    found: dict = {"new": [], "newer": [], "left_out": [], "no_answer": []}
    for name in names:
        if not NAME.match(name):
            found["left_out"].append((name, "name is not of the form pyrmath<name>"))
            continue
        try:
            meta = json.loads(fetch_bytes(f"{base}/pypi/{name}/json"))
        except (OSError, ValueError) as exc:
            found["no_answer"].append((name, type(exc).__name__))
            continue
        reason = repository_check(name, meta)
        if reason is not None:
            found["left_out"].append((name, reason))
            continue
        version = newest_release(meta)
        if version is None:
            found["left_out"].append((name, "no release that is not yanked"))
            continue
        title = " ".join(str((meta.get("info") or {}).get("summary") or "").split())
        if name not in known:
            found["new"].append({"package": name, "key": name[len(PREFIX) :], "version": version, "title": title})
        elif version_key(version) > version_key(config[known[name]]["version"]):
            found["newer"].append({"package": name, "key": known[name], "version": version, "title": ""})
    return found


def toml_text(key: str, row: dict) -> str:
    """Return the text of one table of libraries.toml."""
    title = json.dumps(row["title"], ensure_ascii=False)
    return f'\n[{key}]\npackage = "{row["package"]}"\nversion = "{row["version"]}"\ntitle = {title}\n'


def apply_config(path: Path, rows: list[dict]) -> None:
    """Add new tables and set the version of existing ones in libraries.toml."""
    text = path.read_text(encoding="utf-8")
    existing = tomllib.loads(text)
    for row in sorted(rows, key=operator.itemgetter("package")):
        key = row["key"]
        if key in existing:
            pattern = re.compile(rf'(^\[{re.escape(key)}\]\n(?:[^\[\n].*\n)*?version = ")[^"]*(")', re.MULTILINE)
            text, count = pattern.subn(lambda m, v=row["version"]: m.group(1) + v + m.group(2), text, count=1)
            if count != 1:
                raise ToolError(f"cannot set the version of {key}")
        else:
            text = text.rstrip("\n") + "\n" + toml_text(key, row)
    path.write_text(text, encoding="utf-8")


def apply_pins(path: Path, rows: list[dict]) -> None:
    """Set the pins of the extra `all` in pyproject.toml, sorted by package name."""
    text = path.read_text(encoding="utf-8")
    match = re.search(r"^all = \[(.*)\]$", text, re.MULTILINE)
    if match is None:
        raise ToolError("the extra `all` is missing in pyproject.toml")
    pins = dict(re.findall(r'"(pyrmath[a-z0-9]+)==([^"]+)"', match.group(1)))
    for row in rows:
        pins[row["package"]] = row["version"]
    body = ", ".join(f'"{name}=={pins[name]}"' for name in sorted(pins))
    path.write_text(text[: match.start()] + f"all = [{body}]" + text[match.end() :], encoding="utf-8")


def run_tool(root: Path, *args: str) -> None:
    """Run a tool of the repository with the current Python. Raise ToolError when it fails."""
    done = subprocess.run([sys.executable, *args], cwd=root, capture_output=True, text=True, check=False)
    if done.returncode != 0:
        raise ToolError(f"{' '.join(args)} failed: {done.stderr.strip()[-300:]}")


def fetch_library(root: Path, key: str) -> None:
    """Fetch the stubs of one library (tools/fetch_sources.py --only)."""
    run_tool(root, "tools/fetch_sources.py", "--only", key)


def generate(root: Path) -> None:
    """Run the generators that write the catalog, the llms files and the skill."""
    for tool in ("gen_catalog.py", "gen_llms.py", "gen_skill.py"):
        run_tool(root, f"tools/{tool}")


COUNT_CODE = (
    "import json,sys;sys.path.insert(0,'python')\n"
    "from ricemath_core import catalog, withdrawn\n"
    "rows=catalog.index();local={r['library']:r['callable'] for r in rows}\n"
    "withdrawn.set_hosted(True);catalog.clear_caches()\n"
    "hosted=sum(r['callable'] for r in catalog.index())\n"
    "print(json.dumps({'libs':len(rows),'funcs':sum(r['functions'] for r in rows),'local':sum(local.values()),"
    "'hosted':hosted,'per':local}))\n"
)


def count_numbers(root: Path) -> dict:
    """Return the numbers of libraries, functions and callable functions (local and hosted) of the catalog."""
    done = subprocess.run([sys.executable, "-c", COUNT_CODE], cwd=root, capture_output=True, text=True, check=False)
    if done.returncode != 0:
        raise ToolError(f"count failed: {done.stderr.strip()[-300:]}")
    return json.loads(done.stdout)


def write_numbers(root: Path, numbers: dict) -> None:
    """Set the numbers in each place of NUMBER_PLACES."""
    values = numbers.copy()
    values["other_local"] = numbers["funcs"] - numbers["local"]
    values["other_hosted"] = numbers["funcs"] - numbers["hosted"]
    for name, pattern, template in NUMBER_PLACES:
        path = root / name
        text = path.read_text(encoding="utf-8")
        new, count = re.subn(pattern, lambda _m, t=template: t.format(**values), text, count=1)
        if count != 1:
            raise ToolError(f"the place of the numbers is missing in {name}")
        if new != text:
            path.write_text(new, encoding="utf-8")


def apply_changes(root: Path, found: dict) -> list[tuple[str, str]]:
    """Write the changes for new and newer libraries. Return the libraries that were not added (name, reason)."""
    rows = found["new"] + found["newer"]
    skipped: list[tuple[str, str]] = []
    config_path = root / "tools" / "libraries.toml"
    pyproject = root / "python" / "pyproject.toml"
    before = (config_path.read_text(encoding="utf-8"), pyproject.read_text(encoding="utf-8"))
    apply_config(config_path, rows)
    apply_pins(pyproject, rows)
    for row in rows:
        fetch_library(root, row["key"])
    generate(root)
    numbers = count_numbers(root)
    zero = [r for r in found["new"] if numbers["per"].get(r["key"], 0) == 0]
    if zero:
        # Remove the libraries with 0 callable functions and run again without them.
        config_path.write_text(before[0], encoding="utf-8")
        pyproject.write_text(before[1], encoding="utf-8")
        skipped = [(r["package"], "0 callable functions") for r in zero]
        rows = [r for r in rows if r not in zero]
        found["new"] = [r for r in found["new"] if r not in zero]
        apply_config(config_path, rows)
        apply_pins(pyproject, rows)
        for row in rows:
            fetch_library(root, row["key"])
        generate(root)
        numbers = count_numbers(root)
    write_numbers(root, numbers)
    return skipped


def report_text(found: dict, skipped: list[tuple[str, str]], wrote: bool) -> str:
    """Return the report as Markdown. The text is the same for the same input."""
    lines = ["# New ricemath libraries", ""]
    sections = (
        ("New libraries", [f"`{r['package']}` {r['version']}" for r in found["new"]]),
        ("Newer versions", [f"`{r['package']}` {r['version']}" for r in found["newer"]]),
        ("Left out", [f"`{n}`: {why}" for n, why in found["left_out"] + skipped]),
        ("No answer from PyPI", [f"`{n}`: {why}" for n, why in found["no_answer"]]),
    )
    for title, items in sections:
        lines += [f"## {title}", "", *(f"- {i}" for i in items or ["none"]), ""]
    lines.append("Files were changed." if wrote else "No file was changed.")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None, root: Path = ROOT) -> int:
    """Run the tool. Return the exit code (0 also when nothing is new)."""
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--names")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--report")
    ap.add_argument("--base-url", default=BASE_URL)
    args = ap.parse_args(argv)
    config = load_config(root / "tools" / "libraries.toml")
    try:
        names = read_names_file(Path(args.names)) if args.names else read_index_names(args.base_url)
    except (OSError, ValueError) as exc:
        print(f"FAILED: cannot read the names: {exc}", file=sys.stderr)
        return 1
    found = inspect(names, config, args.base_url)
    skipped: list[tuple[str, str]] = []
    changed = bool(found["new"] or found["newer"])
    if args.write and changed:
        try:
            skipped = apply_changes(root, found)
        except ToolError as exc:
            print(f"FAILED: {exc}", file=sys.stderr)
            return 1
    text = report_text(found, skipped, args.write and changed)
    if args.report:
        Path(args.report).write_text(text, encoding="utf-8")
    print(text, end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
