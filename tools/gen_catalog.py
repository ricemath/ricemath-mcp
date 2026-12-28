"""Write the catalog of the four pilot libraries from their pinned specification files and stubs.

Usage: gen_catalog.py [--check]. Without a flag the file catalog/pilot.json is written.
With --check the catalog is built in memory and compared with the file; a difference fails.
The run is offline. Nothing is guessed: a value the source does not give is null.
"""

import ast
import importlib.util
import json
import re
import sys
from operator import itemgetter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PILOT = ROOT / "tests" / "fixtures" / "pilot"
CATALOG = ROOT / "catalog" / "pilot.json"
PACKAGE_CATALOG = ROOT / "python" / "ricemath_core" / "pilot.json"
SOURCES = ROOT / "catalog" / "sources"
LIBRARY_DIR = ROOT / "python" / "ricemath_core" / "catalog"
INDEX_NAME = "index.json"
VARIANT_ENDINGS = ("_f32", "_u", "_propagate")
LIBRARIES = ["dimensional", "gum", "uncertain", "units-glue"]
CATALOG_VERSION = 2
DRIFT_MESSAGE = "regenerate catalog"
KEEP_ALL_HELPERS = ("uncertain",)  # the test library keeps each public function
LEFT_OUT: list[str] = []
HELPER_NAMES = frozenset(
    {
        "check",
        "check_status",
        "check_phases",
        "batch_kernel",
        "raise_sample",
        "raise_core_example",
        "status_class",
        "class_name",
        "error_class",
        "class_for_status",
        "error_kind_name",
    }
)


def is_binding_helper(name: str, summaries: dict[str, dict]) -> bool:
    """Tell whether a stub function is a helper of the binding: a helper name that the summaries do not list."""
    return (name in HELPER_NAMES or name.startswith("raise_")) and name not in summaries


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


def spec_entry(library: str, path: Path, stub: dict[str, dict] | None = None) -> dict:
    """Build the entry of one specification file."""
    spec = parse_spec(path.read_text(encoding="utf-8"))
    stub = stub or {}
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
        "python": {name: stub.get(name) for name in spec.get("functions", [])},
        "spec_path": f"spec/{library}/{path.name}",
    }


def stub_file(library: str, pilot: Path = PILOT) -> Path:
    """Return the stub file of a library: `__init__.pyi` when it exists, else `_native_pyo3.pyi`."""
    folder = pilot / library / "stubs"
    return folder / "__init__.pyi" if (folder / "__init__.pyi").is_file() else folder / "_native_pyo3.pyi"


IMPORT_ALIAS_MODULES = ("builtins", "collections.abc", "typing")


def alias_map(tree: ast.Module) -> dict[str, ast.expr]:
    """Return the type aliases of a stub: `V = Sequence[float]`, `V: TypeAlias = ...` and
    `from builtins import float as f` (f is an alias of float). A class of the same name wins."""
    aliases: dict[str, ast.expr] = {}
    classes = {node.name for node in tree.body if isinstance(node, ast.ClassDef)}
    for node in tree.body:
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.value is not None:
            ann = ast.unparse(node.annotation)
            if ann in ("TypeAlias", "typing.TypeAlias"):
                aliases[node.target.id] = node.value
        elif isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            aliases[node.targets[0].id] = node.value
        elif isinstance(node, ast.ImportFrom) and node.module in IMPORT_ALIAS_MODULES:
            for item in node.names:
                if item.asname and item.asname not in classes:
                    aliases[item.asname] = ast.Name(id=item.name, ctx=ast.Load())
    return aliases


def resolve(node: ast.expr, aliases: dict[str, ast.expr], depth: int = 0) -> str:
    """Return the text of a type with each alias replaced by its definition."""

    class Replace(ast.NodeTransformer):
        """Replace alias names."""

        def visit_Name(self, node: ast.Name) -> ast.expr:
            """Replace one name when it is an alias."""
            if node.id in aliases and depth < 10:
                return ast.parse(resolve(aliases[node.id], aliases, depth + 1), mode="eval").body
            return node

    return ast.unparse(Replace().visit(ast.parse(ast.unparse(node), mode="eval").body))


def _base_names(node: ast.ClassDef) -> set[str]:
    """Return the names of the base classes and decorators of a class."""
    names = set()
    for item in (*node.bases, *node.decorator_list):
        target = item.func if isinstance(item, ast.Call) else item
        names.add(ast.unparse(target).split(".")[-1])
    return names


def _field(name: str, annotation: ast.expr | None, default: ast.expr | None, aliases: dict[str, ast.expr]) -> dict:
    """Return {name, type, default} of one field or constructor argument."""
    return {
        "name": name,
        "type": resolve(annotation, aliases) if annotation is not None else None,
        "default": ast.unparse(default) if default is not None else None,
    }


def _is_doc(item: ast.stmt) -> bool:
    """Tell whether a statement is a text or `...` (a body with no member)."""
    return isinstance(item, ast.Expr) and isinstance(item.value, ast.Constant)


def _enum_members(node: ast.ClassDef) -> list[str]:
    """Return the member names of an enum class."""
    members: list[str] = []
    for item in node.body:
        if isinstance(item, ast.Assign):
            members += [t.id for t in item.targets if isinstance(t, ast.Name) and not t.id.startswith("_")]
        elif isinstance(item, ast.AnnAssign) and isinstance(item.target, ast.Name):
            members.append(item.target.id)
    return members


def class_map(tree: ast.Module, aliases: dict[str, ast.expr]) -> dict[str, dict]:
    """Return the classes of a stub that a JSON object can make.

    An enum gives {kind: enum, members}. A dataclass or NamedTuple gives {kind: record, fields}; a plain
    class whose body is only an `__init__` gives its constructor arguments as fields. A class with other
    members (a handle with properties or methods) and a class with no constructor are left out.
    """
    out: dict[str, dict] = {}
    for node in tree.body:
        if not isinstance(node, ast.ClassDef) or node.name.startswith("_"):
            continue
        bases = _base_names(node)
        if any(b.endswith(("Enum", "Flag")) for b in bases):
            out[node.name] = {"kind": "enum", "members": _enum_members(node)}
            continue
        init = next((i for i in node.body if isinstance(i, ast.FunctionDef) and i.name == "__init__"), None)
        named = constructors(node, aliases) if init is None else []
        if named:
            out[node.name] = {"kind": "record", "fields": [], "constructors": named}
            continue
        if bases & {"dataclass", "NamedTuple"}:
            fields = [
                _field(i.target.id, i.annotation, i.value, aliases)
                for i in node.body
                if isinstance(i, ast.AnnAssign)
                and isinstance(i.target, ast.Name)
                and "ClassVar" not in ast.unparse(i.annotation)
            ]
        elif init is not None and all(i is init or _is_doc(i) for i in node.body):
            pairs = python_function(init, aliases)["params"][1:]
            fields = pairs
        else:
            continue
        if fields:
            out[node.name] = {"kind": "record", "fields": fields}
    return out


def constructors(node: ast.ClassDef, aliases: dict[str, ast.expr]) -> list[dict]:
    """Return the named constructors of a class: class methods and static methods that return the class."""
    out = []
    for item in node.body:
        if not isinstance(item, ast.FunctionDef) or item.name.startswith("_"):
            continue
        marks = {ast.unparse(d).split(".")[-1] for d in item.decorator_list}
        if not marks & {"classmethod", "staticmethod"}:
            continue
        if item.returns is None or ast.unparse(item.returns).strip("\"'") != node.name:
            continue
        params = python_function(item, aliases)["params"]
        if "classmethod" in marks:
            params = params[1:]  # drop cls
        out.append({"name": item.name, "params": params})
    return out


def used_classes(texts: list[str | None], classes: dict[str, dict]) -> dict[str, dict]:
    """Return the classes that the type texts name, and the classes of their fields, in name order."""
    found: dict[str, dict] = {}
    todo = [t for t in texts if t]
    while todo:
        try:
            tree = ast.parse(todo.pop(), mode="eval")
        except SyntaxError:
            continue
        for item in ast.walk(tree):
            if isinstance(item, ast.Name) and item.id in classes and item.id not in found:
                found[item.id] = classes[item.id]
                todo += [f["type"] for f in classes[item.id].get("fields", [])]
                for ctor in classes[item.id].get("constructors", []):
                    todo += [f["type"] for f in ctor["params"]]
    return {k: found[k] for k in sorted(found)}


def python_function(
    node: ast.FunctionDef, aliases: dict[str, ast.expr], classes: dict[str, dict] | None = None
) -> dict:
    """Return {params: [{name, type, default}], returns, classes?} of one stub function.

    `classes` (from class_map) adds the classes that the input types name."""
    args = node.args
    plain = [*args.posonlyargs, *args.args]
    defaults: list[ast.expr | None] = [None] * (len(plain) - len(args.defaults)) + args.defaults.copy()
    pairs = list(zip(plain, defaults)) + list(zip(args.kwonlyargs, args.kw_defaults))
    params = [
        {
            "name": arg.arg,
            "type": resolve(arg.annotation, aliases) if arg.annotation else None,
            "default": ast.unparse(default) if default is not None else None,
        }
        for arg, default in pairs
    ]
    result = {"params": params, "returns": resolve(node.returns, aliases) if node.returns else None}
    used = used_classes([p["type"] for p in params], classes or {})
    if used:
        result["classes"] = used
    return result


def stub_functions(library: str, pilot: Path = PILOT) -> dict[str, dict]:
    """Return the public module-level functions of the stub of a library; `_f32` forms are left out."""
    tree = ast.parse(stub_file(library, pilot).read_text(encoding="utf-8"))
    aliases = alias_map(tree)
    classes = class_map(tree, aliases)
    out: dict[str, dict] = {}
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and not node.name.startswith("_") and not node.name.endswith("_f32"):
            out.setdefault(node.name, python_function(node, aliases, classes))
    return out


def stub_entries(library: str, stub: Path, only: set[str] | None = None) -> list[dict]:
    """Build one entry for each public module-level function of a `.pyi` file (not `_f32`)."""
    tree = ast.parse(stub.read_text(encoding="utf-8"))
    aliases = alias_map(tree)
    classes = class_map(tree, aliases)
    errors = sorted(node.name for node in tree.body if isinstance(node, ast.ClassDef) and node.name.endswith("Error"))
    entries = []
    seen: set[str] = set()
    for node in tree.body:
        if not isinstance(node, ast.FunctionDef) or node.name.startswith("_") or node.name.endswith("_f32"):
            continue
        if node.name in seen or (only is not None and node.name not in only):
            continue
        if library not in KEEP_ALL_HELPERS and is_binding_helper(node.name, {}):
            LEFT_OUT.append(f"{library}/{node.name}")
            continue
        seen.add(node.name)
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
                "signatures": [f"def {node.name}({args}) -> {ast.unparse(node.returns) if node.returns else 'None'}"],
                "types": [],
                "unit": None,
                "errors": errors,
                "python": {node.name: python_function(node, aliases, classes)},
                "spec_path": None,
            }
        )
    return entries


def build_entries(pilot: Path = PILOT) -> list[dict]:
    """Return all entries, sorted by (library, name)."""
    entries: list[dict] = []
    for library in LIBRARIES:
        spec_dir = pilot / library / "spec"
        stub = stub_file(library, pilot)
        if spec_dir.is_dir():
            funcs = stub_functions(library, pilot)
            specs = [spec_entry(library, p, funcs) for p in sorted(spec_dir.glob("*.yaml"))]
            listed = {name for e in specs for name in e["functions"]}
            entries += specs
            entries += stub_entries(library, stub, set(funcs) - listed)
        else:
            entries += stub_entries(library, stub)
    return sorted(entries, key=itemgetter("library", "name"))


def count_sources(pilot: Path = PILOT) -> int:
    """Count the entries that the sources give: spec files plus stub-only functions."""
    return len(build_entries(pilot))


def render(pilot: Path = PILOT) -> str:
    """Return the text of the catalog file; each Python signature is on one line."""
    entries = build_entries(pilot)
    marks: dict[str, str] = {}
    shown = []
    for entry in entries:
        python = {}
        for name, value in entry["python"].items():
            mark = f"@@{len(marks)}@@"
            marks[mark] = json.dumps(value, ensure_ascii=False)
            python[name] = mark
        shown.append(entry | {"python": python})
    text = json.dumps(shown, indent=2, ensure_ascii=False)
    for mark, compact in marks.items():
        text = text.replace(json.dumps(mark), compact)
    return text + "\n"


def check(pilot: Path = PILOT, catalog: Path = CATALOG, package: Path = PACKAGE_CATALOG) -> str | None:
    """Return None when both catalog files match the sources, or the failure message."""
    text = render(pilot)
    for path in (catalog, package):
        if not path.is_file() or path.read_text(encoding="utf-8") != text:
            return DRIFT_MESSAGE
    return None


def source_stubs(folder: Path) -> list[Path]:
    """Return the stub files of one library folder: `__init__.pyi` first, then `_native_pyo3.pyi`."""
    found = sorted(folder.glob("stubs/*/*.pyi"), key=lambda p: (p.name != "__init__.pyi", p.name))
    return [p for p in found if p.name in ("__init__.pyi", "_native_pyo3.pyi")]


def name_in_words(name: str) -> str:
    """Return a function name as plain words."""
    return name.replace("_", " ").strip()


def main_name(name: str, names: set[str]) -> str | None:
    """Return the main function of a `_f32`, `_u` or `_propagate` form, or None."""
    for ending in VARIANT_ENDINGS:
        if name.endswith(ending) and name[: -len(ending)] in names:
            return name[: -len(ending)]
    return None


def assistant_rows(folder: Path) -> dict[str, dict]:
    """Return {function: entry} of the assistant.json of a library folder, or {} when it has none."""
    path = folder / "assistant.json"
    if not path.is_file():
        return {}
    spec = importlib.util.spec_from_file_location(
        "_assistant_data", ROOT / "python" / "ricemath_core" / "assistant_data.py"
    )
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    _, entries = module.parse(json.loads(path.read_text(encoding="utf-8")))
    return {e["name"]: e for e in entries}


def add_assistant(entry: dict, row: dict | None) -> None:
    """Put the assistant data into a stub entry. A function with no data keeps the present form."""
    if row is None:
        return
    entry["summary"] = row["summary"]
    entry["group"] = row["group"]
    entry["other_names"] = row["other_names"]
    entry["whole_task"] = row["whole_task"]
    entry["assistant_inputs"] = row["assistant_inputs"]
    entry["outputs"] = row["outputs"]
    entry["forms"] = row["forms"]
    entry["example"] = row["example"]
    entry["source"] = row["source"]
    entry["notice"] = row["notice"]
    entry.pop("summary_from_name", None)


def _summaries(folder: Path) -> dict[str, dict]:
    """Return the summary rows of a library by function name."""
    path = folder / "summaries.json"
    if not path.is_file():
        return {}
    return {row["function"]: row for row in json.loads(path.read_text(encoding="utf-8"))}


def source_entries(library: str, folder: Path) -> list[dict]:
    """Build the entries of a library that is not a pilot library, from its stubs and summaries."""
    functions: dict[str, ast.FunctionDef] = {}
    aliases: dict[str, ast.expr] = {}
    classes: dict[str, dict] = {}
    for stub in source_stubs(folder):
        tree = ast.parse(stub.read_text(encoding="utf-8"))
        aliases = alias_map(tree) | aliases
        classes = class_map(tree, alias_map(tree)) | classes
        for node in tree.body:
            if isinstance(node, ast.FunctionDef) and not node.name.startswith("_"):
                functions.setdefault(node.name, node)
    summaries = _summaries(folder)
    for name in [n for n in functions if is_binding_helper(n, summaries)]:
        del functions[name]
        LEFT_OUT.append(f"{library}/{name}")
    assistant = assistant_rows(folder)
    names = set(functions)
    variants: dict[str, list[str]] = {}
    for name in sorted(names):
        base = main_name(name, names)
        if base:
            variants.setdefault(base, []).append(name[len(base) + 1 :])
    entries = []
    for name in sorted(names):
        if main_name(name, names):
            continue
        node = functions[name]
        row = summaries.get(name, {})
        entry = {
            "catalog_version": CATALOG_VERSION,
            "library": library,
            "kind": "stub",
            "name": name,
            "module": None,
            "status": None,
            "functions": [name],
            "summary": row.get("summary") or name_in_words(name),
            "group": row.get("group"),
            "page": row.get("page"),
            "signatures": [
                f"def {name}({ast.unparse(node.args)}) -> {ast.unparse(node.returns) if node.returns else 'None'}"
            ],
            "types": [],
            "unit": None,
            "errors": [],
            "python": {name: python_function(node, aliases, classes)},
            "spec_path": None,
            "variants": variants.get(name, []),
        }
        if not row.get("summary"):
            entry["summary_from_name"] = True
        add_assistant(entry, assistant.get(name))
        entries.append(entry)
    return entries


def library_outputs(sources: Path = SOURCES, pilot_catalog: Path = CATALOG) -> dict[str, str]:
    """Return {file name: text} for the index and for each library file."""
    pilot = json.loads(pilot_catalog.read_text(encoding="utf-8"))
    index_rows = json.loads((sources / "INDEX.json").read_text(encoding="utf-8"))
    out: dict[str, str] = {}
    index = []
    for library in sorted(index_rows):
        if library in LIBRARIES:
            entries = [e for e in pilot if e["library"] == library]
        else:
            entries = source_entries(library, sources / library)
        row = index_rows[library]
        count = sum(len(e["functions"]) for e in entries)
        item = {
            "library": library,
            "title": row["title"],
            "package": row["package"],
            "version": row.get("version"),
            "functions": count,
        }
        if row.get("released") is False:
            item = {k: v for k, v in item.items() if k != "version"} | {"released": False}
        index.append(item)
        out[f"{library}.json"] = "[\n" + ",\n".join(json.dumps(e, ensure_ascii=False) for e in entries) + "\n]\n"
    out[INDEX_NAME] = "[\n" + ",\n".join(json.dumps(r, ensure_ascii=False) for r in index) + "\n]\n"
    return out


def check_libraries(sources: Path = SOURCES, out_dir: Path = LIBRARY_DIR, pilot_catalog: Path = CATALOG) -> str | None:
    """Return None when the library files match the sources, or the failure message."""
    want = library_outputs(sources, pilot_catalog)
    have = {p.name for p in out_dir.glob("*.json")} if out_dir.is_dir() else set()
    if have != set(want):
        return DRIFT_MESSAGE
    for name, text in want.items():
        if (out_dir / name).read_text(encoding="utf-8") != text:
            return DRIFT_MESSAGE
    return None


def main(argv: list[str]) -> int:
    """Write the catalog, or check it with --check."""
    if "--check" in argv:
        message = check() or check_libraries()
        if message:
            print(message)
            return 1
        return 0
    LEFT_OUT.clear()
    text = render()
    for path in (CATALOG, PACKAGE_CATALOG):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    LIBRARY_DIR.mkdir(parents=True, exist_ok=True)
    for name, body in library_outputs().items():
        (LIBRARY_DIR / name).write_text(body, encoding="utf-8")
    print(f"left out {len(LEFT_OUT)} helper functions of the bindings")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
