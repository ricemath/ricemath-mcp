"""Collect the stubs and summaries of the ricemath libraries into catalog/sources/.

Usage: fetch_sources.py [--config FILE] [--out DIR] [--index FILE_OR_URL] [--only NAME] [--list]
        [--base-url URL] [--folder NAME=PATH]
A wheel that holds assistant.json gives it to catalog/sources/<name>/assistant.json after a check of its form.
--folder NAME=PATH (can be repeated) takes the stubs and assistant.json from PATH/python/ of a checkout, not from
PyPI. The record in INDEX.json then has released false and no version, wheel or hash. No path is written to a file.
This tool needs the network. The gate never runs it. A person runs it and commits the result.
Standard library only. Exit code 1 when one library failed.
"""

import argparse
import ast
import copy
import hashlib
import importlib.util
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


ASSISTANT = "assistant.json"


def check_assistant(data: bytes, where: str) -> bytes:
    """Return the bytes of an assistant.json when its form is right, or raise FetchError.

    The check is the one that the server uses (python/ricemath_core/assistant_data.py).
    """
    path = ROOT / "python" / "ricemath_core" / "assistant_data.py"
    spec = importlib.util.spec_from_file_location("_assistant_check", path)
    if spec is None or spec.loader is None:
        raise FetchError("the form check is missing")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    try:
        module.parse(json.loads(data.decode("utf-8")))
    except (ValueError, UnicodeDecodeError, RecursionError) as exc:
        raise FetchError(f"{ASSISTANT} of {where} has a wrong form: {exc}") from exc
    return data


def wheel_assistant(wheel: bytes) -> bytes | None:
    """Return the assistant.json of the wheel (a file in a top folder), or None."""
    with zipfile.ZipFile(io.BytesIO(wheel)) as zf:
        for info in sorted(zf.infolist(), key=lambda i: i.filename):
            parts = info.filename.split("/")
            if len(parts) == 2 and parts[1] == ASSISTANT and safe_name(info.filename) and not info.is_dir():
                return check_assistant(read_member(zf, info), "the wheel")
    return None


def store_assistant(out: Path, name: str, data: bytes | None) -> None:
    """Write catalog/sources/<name>/assistant.json, or remove an old one when there is none."""
    path = out / name / ASSISTANT
    if data is None:
        path.unlink(missing_ok=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def fetch_folder(name: str, folder: Path, out: Path, spec: dict) -> dict:
    """Take the stubs and assistant.json of a checkout (folder/python/). Return the INDEX.json record."""
    base = folder / "python"
    if not base.is_dir():
        raise FetchError(f"no python/ folder in the folder of {name}")
    files: dict[str, bytes] = {}
    assistant: bytes | None = None
    for path in sorted(base.rglob("*")):
        rel = path.relative_to(base).as_posix()
        if not path.is_file() or not safe_name(rel):
            continue
        if path.name.endswith(".pyi") or path.name == "py.typed":
            if path.stat().st_size > MAX_FILE:
                raise FetchError(f"file above 2 MB: {rel}")
            files[rel] = path.read_bytes()
        elif path.name == ASSISTANT and rel.count("/") == 1:
            assistant = check_assistant(path.read_bytes(), name)
    if not any(n.endswith(".pyi") for n in files):
        raise FetchError("no .pyi file in the folder")
    target = out / name / "stubs"
    if target.exists():
        shutil.rmtree(target)
    for rel, data in files.items():
        dest = target / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
    store_assistant(out, name, assistant)
    return {
        "package": spec.get("package", f"pyrmath{name.replace('-', '')}"),
        "released": False,
        "functions": count_functions(files),
        "stub_source": "pyi",
        "summaries": 0,
        "title": spec.get("title", ""),
    }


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


def read_member(zf: zipfile.ZipFile, info: zipfile.ZipInfo) -> bytes:
    """Read one zip member and refuse a file above the size limit."""
    if info.file_size > MAX_FILE:
        raise FetchError(f"file above 2 MB: {info.filename}")
    data = zf.read(info)
    if len(data) > MAX_FILE:
        raise FetchError(f"file above 2 MB: {info.filename}")
    return data


def _all_names(node: ast.Assign) -> list[str] | None:
    """Return the string names of `__all__ = [...]`, or None for any other assignment."""
    if not any(isinstance(t, ast.Name) and t.id == "__all__" for t in node.targets):
        return None
    if not isinstance(node.value, ast.List | ast.Tuple):
        return None
    return [e.value for e in node.value.elts if isinstance(e, ast.Constant) and isinstance(e.value, str)]


def _collect_module(tree: ast.Module) -> tuple[dict, dict, list[str], list[str] | None]:
    """Return the definitions, the assignments, the names in order and `__all__` (or None)."""
    defs: dict[str, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef] = {}
    assigns: dict[str, ast.stmt] = {}
    order: list[str] = []
    exported: list[str] | None = None
    for node in tree.body:
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
            defs[node.name] = node
            order.append(node.name)
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            assigns[node.target.id] = node
            order.append(node.target.id)
        elif isinstance(node, ast.Assign):
            listed = _all_names(node)
            if listed is not None:
                exported = listed
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id != "__all__":
                    assigns[target.id] = node
                    order.append(target.id)
        elif isinstance(node, ast.ImportFrom):
            order.extend(item.asname or item.name for item in node.names if item.name != "*")
    return defs, assigns, order, exported


def _name_lines(name: str, defs: dict, assigns: dict[str, ast.stmt]) -> list[str]:
    """Return the stub lines of one public name."""
    node = defs.get(name)
    if isinstance(node, ast.ClassDef):
        return class_lines(node)
    if node is not None:
        return func_lines(node, "")
    ann = assigns.get(name)
    if isinstance(ann, ast.AnnAssign):
        return [f"{name}: {ast.unparse(ann.annotation)}"]
    if ann is not None:
        return [f"{name} = ..."]
    return [f"# {name}: not defined in this module"]


def _private_imports(tree: ast.Module, path: str, public: str) -> list[tuple[str, str]]:
    """List matching private relative imports that stay in the same package."""
    folder = PurePosixPath(path).parent
    root = PurePosixPath(path).parts[0]
    imports: list[tuple[str, str]] = []
    for node in tree.body:
        if not isinstance(node, ast.ImportFrom) or not node.level or not node.module:
            continue
        if not node.module.split(".")[0].startswith("_"):
            continue
        parent = folder
        for _ in range(node.level - 1):
            parent = parent.parent
        target = parent.joinpath(*node.module.split("."))
        if not target.parts or target.parts[0] != root:
            continue
        for item in node.names:
            if (item.asname or item.name) == public:
                imports.extend(
                    (candidate, item.name) for candidate in (str(target) + ".py", str(target / "__init__.py"))
                )
    return imports


def _imported_definition(
    sources: dict[str, bytes], path: str, public: str, steps: int = 0
) -> ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef | None:
    """Find a definition through at most three private relative imports, without running code."""
    try:
        tree = ast.parse(sources[path].decode("utf-8"), filename=path)
    except (KeyError, SyntaxError, UnicodeDecodeError):
        return None
    defs, _, _, _ = _collect_module(tree)
    if public in defs:
        return copy.deepcopy(defs[public])
    if steps >= 3:
        return None
    for candidate, imported in _private_imports(tree, path, public):
        found = _imported_definition(sources, candidate, imported, steps + 1)
        if found is not None:
            found.name = public
            return found
    return None


def stub_text(source: bytes, name: str, sources: dict[str, bytes] | None = None) -> str:
    """Write a stub for one .py module with ast only. The code is never run or imported.

    Each public name gets its signature with defaults, the first docstring line and `...`.
    A function with no return annotation gets no return type.
    """
    try:
        tree = ast.parse(source.decode("utf-8"), filename=name)
    except (SyntaxError, UnicodeDecodeError) as exc:
        raise FetchError(f"source does not parse: {name}: {exc}") from exc
    defs, assigns, order, exported = _collect_module(tree)
    if exported is not None:
        names = exported
    else:
        names = [n for n in dict.fromkeys(order) if not n.startswith("_")]
    lines: list[str] = []
    for public in names:
        if public not in defs and sources is not None:
            found = _imported_definition(sources, name, public)
            if found is not None:
                defs[public] = found
        lines += _name_lines(public, defs, assigns)
    return "\n".join(lines) + "\n"


def doc_line(node: ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef, indent: str) -> list[str]:
    """Return the first line of the docstring as a string statement, or nothing."""
    doc = ast.get_docstring(node, clean=True)
    if not doc or not doc.strip():
        return []
    return [f"{indent}{doc.strip().splitlines()[0]!r}"]


def func_lines(node: ast.FunctionDef | ast.AsyncFunctionDef, indent: str) -> list[str]:
    """Return the stub lines of one function."""
    kw = "async def" if isinstance(node, ast.AsyncFunctionDef) else "def"
    ret = f" -> {ast.unparse(node.returns)}" if node.returns is not None else ""
    head = f"{indent}{kw} {node.name}({ast.unparse(node.args)}){ret}:"
    body = doc_line(node, indent + "    ") + [f"{indent}    ..."]
    return [head, *body]


def class_lines(node: ast.ClassDef) -> list[str]:
    """Return the stub lines of one class with its public methods and __init__."""
    bases = ", ".join(ast.unparse(b) for b in node.bases)
    head = f"class {node.name}({bases}):" if bases else f"class {node.name}:"
    body = doc_line(node, "    ")
    for child in node.body:
        if isinstance(child, ast.FunctionDef | ast.AsyncFunctionDef) and (
            not child.name.startswith("_") or child.name == "__init__"
        ):
            body += func_lines(child, "    ")
    return [head, *(body or ["    ..."])]


def _scan_wheel(wheel: bytes) -> tuple[dict[str, bytes], dict[str, bytes], list[str]]:
    """Return the .pyi and py.typed members, the public .py sources and the typed directories."""
    found: dict[str, bytes] = {}
    sources: dict[str, bytes] = {}
    typed_dirs: list[str] = []
    with zipfile.ZipFile(io.BytesIO(wheel)) as zf:
        for info in sorted(zf.infolist(), key=lambda i: i.filename):
            name = info.filename
            if info.is_dir():
                continue
            if not safe_name(name):
                raise FetchError(f"unsafe path in wheel: {name}")
            base = name.rsplit("/", 1)[-1]
            if base == "py.typed":
                typed_dirs.append(name[: -len(base)])
            if name.endswith(".pyi") or base == "py.typed":
                found[name] = read_member(zf, info)
            elif name.endswith(".py"):
                sources[name] = read_member(zf, info)
    return found, sources, typed_dirs


def extract_stubs(wheel: bytes) -> tuple[dict[str, bytes], str]:
    """Return the stub files of the wheel and where they came from.

    A wheel with .pyi files gives them with source "pyi". A wheel with py.typed and
    no .pyi file gives one stub per public .py module with source "source".
    """
    found, sources, typed_dirs = _scan_wheel(wheel)
    if any(n.endswith(".pyi") for n in found):
        return found, "pyi"
    if not typed_dirs:
        raise FetchError("no .pyi file in the wheel")
    stubs: dict[str, bytes] = {}
    for name, data in sorted(sources.items()):
        base = PurePosixPath(name).name
        if (base == "__init__.py" or not base.startswith("_")) and any(name.startswith(d) for d in typed_dirs):
            stubs[name[:-3] + ".pyi"] = stub_text(data, name, sources).encode("utf-8")
    if not stubs:
        raise FetchError("no typed .py module in the wheel")
    return stubs, "source"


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
    files, stub_source = extract_stubs(wheel)
    assistant = wheel_assistant(wheel)
    count = count_functions(files)
    target = out / name / "stubs"
    if target.exists():
        shutil.rmtree(target)
    for rel, data in files.items():
        dest = target / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
    store_assistant(out, name, assistant)
    return {
        "package": package,
        "released": True,
        "version": version,
        "wheel": wheel_info["filename"],
        "sha256": digest,
        "functions": count,
        "stub_source": stub_source,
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
    ap.add_argument("--folder", action="append", default=[], metavar="NAME=PATH")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--base-url", default=BASE_URL)
    args = ap.parse_args(argv)
    libs = tomllib.loads(Path(args.config).read_text(encoding="utf-8"))
    folders: dict[str, str] = {}
    for item in args.folder:
        key, sep, path = item.partition("=")
        if not sep or not key or not path:
            print(f"--folder needs NAME=PATH: {item}", file=sys.stderr)
            return 1
        folders[key] = path
    args.folders = folders
    if args.only:
        if args.only not in libs and args.only not in folders:
            print(f"unknown library: {args.only}", file=sys.stderr)
            return 1
        libs = {args.only: libs[args.only]} if args.only in libs else {}
        args.folders = {k: v for k, v in folders.items() if k == args.only}
    if args.list:
        for name, spec in sorted(libs.items()):
            print(f"{name}\t{spec['package']}\t{spec['version']}\t{spec.get('title', '')}")
        return 0
    return run(libs, Path(args.out), args)


def _load_entries(args: argparse.Namespace, failed: list[str]) -> list[dict] | None:
    """Load the summaries index when asked; record a failure."""
    try:
        return load_index(args.index) if args.index else None
    except (FetchError, OSError, ValueError) as exc:
        print(f"FAILED index: {exc}", file=sys.stderr)
        failed.append("index")
        return None


def _jobs(libs: dict, args: argparse.Namespace) -> dict[str, tuple[dict, Path | None]]:
    """Map each name to its spec and its folder (None for a wheel)."""
    jobs: dict[str, tuple[dict, Path | None]] = {n: (s, None) for n, s in libs.items() if n not in args.folders}
    for name, path in args.folders.items():
        jobs[name] = (libs.get(name, {}), Path(path))
    return jobs


def run(libs: dict, out: Path, args: argparse.Namespace) -> int:
    """Fetch each library. Return 1 when one failed."""
    out = Path(args.out)
    index_path = out / "INDEX.json"
    try:
        old = json.loads(index_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        old = {}
    failed: list[str] = []
    missing: list[str] = []
    entries = _load_entries(args, failed)
    for name, (spec, folder) in sorted(_jobs(libs, args).items()):
        try:
            if folder is not None:
                record = fetch_folder(name, folder, out, spec)
            else:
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
