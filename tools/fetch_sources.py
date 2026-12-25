"""Collect the stubs and summaries of the ricemath libraries into catalog/sources/.

Usage: fetch_sources.py [--config FILE] [--out DIR] [--index FILE_OR_URL] [--only NAME] [--list]
        [--base-url URL]
This tool needs the network. The gate never runs it. A person runs it and commits the result.
Standard library only. Exit code 1 when one library failed.
"""

import argparse
import ast
import hashlib
import io
import json
import operator
import shutil
import sys
import tomllib
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent.parent
MAX_FILE = 2 * 1024 * 1024
MAX_WHEEL = 100 * 1024 * 1024
BASE_URL = "https://pypi.org"
FIELDS = ("library", "function", "summary", "group", "page")


class FetchError(Exception):
    """A problem with one library. The run goes on with the next one."""


def download(url: str, limit: int) -> bytes:
    """Read a URL and refuse an answer above the limit."""
    with urllib.request.urlopen(url, timeout=60) as response:
        data = response.read(limit + 1)
    if len(data) > limit:
        raise FetchError(f"answer above {limit} bytes: {url}")
    return data


def pick_wheel(meta: dict) -> dict:
    """Take one wheel (any platform). The first file name in sorted order wins."""
    wheels = sorted(
        (u for u in meta.get("urls", []) if u.get("packagetype") == "bdist_wheel"),
        key=operator.itemgetter("filename"),
    )
    if not wheels:
        raise FetchError("no wheel in the release")
    return wheels[0]


def safe_name(name: str) -> bool:
    """True when a zip path is relative and has no `..` part."""
    if name.startswith("/") or "\\" in name:
        return False
    return ".." not in PurePosixPath(name).parts


def extract_stubs(wheel: bytes) -> dict[str, bytes]:
    """Return the .pyi files and py.typed of the wheel, keyed by relative path."""
    found: dict[str, bytes] = {}
    with zipfile.ZipFile(io.BytesIO(wheel)) as zf:
        for info in sorted(zf.infolist(), key=lambda i: i.filename):
            name = info.filename
            if info.is_dir():
                continue
            if not safe_name(name):
                raise FetchError(f"unsafe path in wheel: {name}")
            base = name.rsplit("/", 1)[-1]
            if not (name.endswith(".pyi") or base == "py.typed"):
                continue
            if info.file_size > MAX_FILE:
                raise FetchError(f"file above 2 MB: {name}")
            data = zf.read(info)
            if len(data) > MAX_FILE:
                raise FetchError(f"file above 2 MB: {name}")
            found[name] = data
    if not any(n.endswith(".pyi") for n in found):
        raise FetchError("no .pyi file in the wheel")
    return found


def count_functions(files: dict[str, bytes]) -> int:
    """Count the functions and methods that the stub files define."""
    total = 0
    for name, data in files.items():
        if not name.endswith(".pyi"):
            continue
        try:
            tree = ast.parse(data.decode("utf-8"))
        except (SyntaxError, UnicodeDecodeError) as exc:
            raise FetchError(f"stub does not parse: {name}: {exc}") from exc
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
                total += 1
    return total


def write_json(path: Path, value: object) -> None:
    """Write JSON in one fixed form so that equal input gives equal bytes."""
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    path.write_bytes(text.encode("utf-8"))


def load_index(source: str) -> list[dict]:
    """Read the search index from a file or an address."""
    if source.startswith(("http://", "https://")):
        raw = download(source, 200 * 1024 * 1024)
    else:
        raw = Path(source).read_bytes()
    entries = json.loads(raw.decode("utf-8"))
    if not isinstance(entries, list):
        raise FetchError("the index is not a JSON list")
    return entries


def summaries_for(entries: list[dict], library: str) -> list[dict]:
    """Keep the entries of one library, with the five text fields only."""
    out = [
        {k: str(entry.get(k, "")) for k in FIELDS}
        for entry in entries
        if isinstance(entry, dict) and entry.get("library") == library
    ]
    out.sort(key=operator.itemgetter("function", "page", "group", "summary"))
    return out


def fetch_library(name: str, spec: dict, out: Path, base: str) -> dict:
    """Fetch one library, write its stubs and return its INDEX.json record."""
    package, version = spec["package"], spec["version"]
    meta = json.loads(download(f"{base}/pypi/{package}/{version}/json", MAX_FILE * 10))
    wheel_info = pick_wheel(meta)
    if wheel_info.get("size", 0) > MAX_WHEEL:
        raise FetchError("wheel above 100 MB")
    wheel = download(wheel_info["url"], MAX_WHEEL)
    digest = hashlib.sha256(wheel).hexdigest()
    if digest != wheel_info.get("digests", {}).get("sha256"):
        raise FetchError("sha256 of the wheel does not match")
    files = extract_stubs(wheel)
    count = count_functions(files)
    target = out / name / "stubs"
    if target.exists():
        shutil.rmtree(target)
    for rel, data in files.items():
        dest = target / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
    return {
        "package": package,
        "version": version,
        "wheel": wheel_info["filename"],
        "sha256": digest,
        "functions": count,
        "summaries": 0,
        "title": spec.get("title", ""),
    }


def main(argv: list[str] | None = None) -> int:
    """Run the tool. Return 1 when a library failed."""
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", default=str(ROOT / "tools" / "libraries.toml"))
    ap.add_argument("--out", default=str(ROOT / "catalog" / "sources"))
    ap.add_argument("--index")
    ap.add_argument("--only")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--base-url", default=BASE_URL)
    args = ap.parse_args(argv)
    libs = tomllib.loads(Path(args.config).read_text(encoding="utf-8"))
    if args.only:
        if args.only not in libs:
            print(f"unknown library: {args.only}", file=sys.stderr)
            return 1
        libs = {args.only: libs[args.only]}
    if args.list:
        for name, spec in sorted(libs.items()):
            print(f"{name}\t{spec['package']}\t{spec['version']}\t{spec.get('title', '')}")
        return 0
    return run(libs, Path(args.out), args)


def run(libs: dict, out: Path, args: argparse.Namespace) -> int:
    """Fetch each library. Return 1 when one failed."""
    out = Path(args.out)
    index_path = out / "INDEX.json"
    try:
        old = json.loads(index_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        old = {}
    entries: list[dict] | None = None
    failed: list[str] = []
    missing: list[str] = []
    try:
        if args.index:
            entries = load_index(args.index)
    except (FetchError, OSError, ValueError) as exc:
        print(f"FAILED index: {exc}", file=sys.stderr)
        failed.append("index")
    for name, spec in sorted(libs.items()):
        try:
            record = fetch_library(name, spec, out, args.base_url)
            if entries is not None:
                found = summaries_for(entries, name)
                write_json(out / name / "summaries.json", found)
                record["summaries"] = len(found)
                if not found:
                    missing.append(name)
            old[name] = record
            print(f"ok {name}")
        except (FetchError, OSError, ValueError, KeyError, zipfile.BadZipFile) as exc:
            print(f"FAILED {name}: {exc}", file=sys.stderr)
            failed.append(name)
    write_json(index_path, old)
    if missing:
        print("no summaries for: " + ", ".join(missing))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
