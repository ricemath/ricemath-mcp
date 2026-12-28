"""A stub's `from builtins/typing import NAME as OTHER` gives OTHER the real type in the catalog."""

import ast
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).parent.parent
BAD_NAMES = {"f", "_f", "Seq", "_Sequence", "M"}


def load_tool(name: str):
    """Load a script of tools/ as a module."""
    spec = importlib.util.spec_from_file_location(name, ROOT / "tools" / f"{name}.py")
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


gen = load_tool("gen_catalog")


def functions_of(source: str) -> dict[str, dict]:
    """Return {name: python_function} for a stub given as text."""
    tree = ast.parse(source)
    aliases = gen.alias_map(tree)
    return {n.name: gen.python_function(n, aliases) for n in tree.body if isinstance(n, ast.FunctionDef)}


def test_from_builtins_import_float_as_name_gives_float():
    # Form: from builtins import float as f
    got = functions_of("from builtins import float as f\ndef g(x: f) -> f: ...\n")
    assert got["g"]["params"][0]["type"] == "float"
    assert got["g"]["returns"] == "float"


def test_from_builtins_import_float_as_underscore_name_gives_float():
    # Form: from builtins import float as _f
    got = functions_of("from builtins import float as _f\ndef g(x: _f) -> None: ...\n")
    assert got["g"]["params"][0]["type"] == "float"


def test_from_collections_abc_import_sequence_as_second_name():
    # Form: from collections.abc import Sequence as _Sequence
    got = functions_of("from collections.abc import Sequence as _Sequence\ndef g(x: _Sequence[float]) -> None: ...\n")
    assert got["g"]["params"][0]["type"] == "Sequence[float]"


def test_from_typing_import_mutable_sequence_as_short_name():
    # Form: from typing import MutableSequence as M
    got = functions_of("from typing import MutableSequence as M\ndef g(x: M[float]) -> None: ...\n")
    assert got["g"]["params"][0]["type"] == "MutableSequence[float]"


def test_import_without_as_changes_nothing():
    # Form: from builtins import float (no alias): the name stays float, nothing is added
    aliases = gen.alias_map(ast.parse("from builtins import float\n"))
    assert aliases == {}


def test_import_from_other_module_is_not_read():
    # Form: from numpy import float64 as f: only the three modules count
    aliases = gen.alias_map(ast.parse("from numpy import float64 as f\n"))
    assert "f" not in aliases


def test_class_of_the_same_name_wins():
    # A stub that defines class f keeps its own class; the import does not replace it.
    source = "from builtins import float as f\nclass f: ...\ndef g(x: f) -> None: ...\n"
    got = functions_of(source)
    assert got["g"]["params"][0]["type"] == "f"


def test_real_catalog_concentric_spheres_takes_float():
    entries = json.loads(
        (ROOT / "python" / "ricemath_core" / "catalog" / "viewfactor.json").read_text(encoding="utf-8")
    )
    entry = next(e for e in entries if e["name"] == "concentric_spheres")
    params = {p["name"]: p["type"] for p in entry["python"]["concentric_spheres"]["params"]}
    assert params["r_inner"] == "float"


def test_real_catalog_one_stability_and_one_ht_conv_function_are_callable():
    for library in ("stability", "ht-conv"):
        entries = json.loads(
            (ROOT / "python" / "ricemath_core" / "catalog" / f"{library}.json").read_text(encoding="utf-8")
        )
        entry = entries[0]
        python = entry["python"][entry["name"]]
        assert python["params"], library
        for param in python["params"]:
            assert param["type"] is not None, (library, param)
            assert param["type"] not in BAD_NAMES, (library, param)


def test_real_catalog_has_no_bad_type_names():
    for path in (ROOT / "python" / "ricemath_core" / "catalog").glob("*.json"):
        if path.name == "index.json":
            continue
        for entry in json.loads(path.read_text(encoding="utf-8")):
            for function in entry["python"].values():
                if function is None:
                    continue
                types = [p["type"] for p in function["params"]] + [function["returns"]]
                for text in types:
                    assert text not in BAD_NAMES, (path.name, entry["name"], text)
