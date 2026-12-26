"""Tests of assistant.json in tools/fetch_sources.py and tools/gen_catalog.py. Small made wheel and folder."""

import importlib.util
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))

from test_fetch_sources import STUB, add_package, run_tool, serve  # noqa: E402

TOOLS = Path(__file__).resolve().parent.parent / "tools"
spec = importlib.util.spec_from_file_location("gen_catalog_tool", TOOLS / "gen_catalog.py")
assert spec is not None
assert spec.loader is not None
gen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen)

DATA = {
    "library": "aa",
    "groups": [{"id": "g1", "title": "Group one"}],
    "functions": [
        {
            "function": "f",
            "summary": "a plain summary",
            "other_names": ["twin name"],
            "group": "g1",
            "whole_task": True,
            "inputs": [{"name": "x", "unit": "m", "meaning": "the length"}],
            "outputs": [],
            "forms": [],
            "example": {"arguments": {"x": 1}, "result": 1},
            "source": "a book",
        }
    ],
}


def catalog_of(out: Path) -> tuple[list[dict], list[dict]]:
    """Return the index rows and the entries of library aa made from the sources in out."""
    pilot = Path(__file__).resolve().parent.parent / "catalog" / "pilot.json"
    files = gen.library_outputs(out, pilot)
    return json.loads(files["index.json"]), json.loads(files["aa.json"])


def test_wheel_with_assistant_json(tmp_path):
    """Given a wheel with assistant.json, when the tool runs, then the file is copied and the catalog uses it."""
    routes: dict = {}
    server, base = serve(routes)
    text = json.dumps(DATA).encode()
    add_package(routes, base, "pyrmathaa", {"pkg/__init__.pyi": STUB, "pkg/assistant.json": text})
    try:
        code, out = run_tool(tmp_path, base, ["aa"])
    finally:
        server.shutdown()
    assert code == 0
    assert (out / "aa/assistant.json").read_bytes() == text
    index, entries = catalog_of(out)
    assert index[0]["version"] == "1.0"
    assert json.loads((out / "INDEX.json").read_text())["aa"]["released"] is True
    entry = entries[0]
    assert entry["other_names"] == ["twin name"] and entry["assistant_inputs"][0]["unit"] == "m"
    assert entry["whole_task"] is True and entry["group"] == "Group one" and entry["source"] == "a book"


def test_wheel_with_bad_assistant_json_fails(tmp_path, capsys):
    """A wheel with a damaged assistant.json fails and writes nothing."""
    routes: dict = {}
    server, base = serve(routes)
    add_package(routes, base, "pyrmathaa", {"pkg/__init__.pyi": STUB, "pkg/assistant.json": b'{"library": 1}'})
    try:
        code, out = run_tool(tmp_path, base, ["aa"])
    finally:
        server.shutdown()
    assert code == 1 and "FAILED aa" in capsys.readouterr().err
    assert not (out / "aa").exists()


def test_folder_of_unreleased_library(tmp_path):
    """Given a folder of an unreleased library, when --folder runs, then released is false and no path is written."""
    checkout = tmp_path / "checkout"
    (checkout / "python/pkg").mkdir(parents=True)
    (checkout / "python/pkg/__init__.pyi").write_bytes(STUB)
    (checkout / "python/pkg/assistant.json").write_text(json.dumps(DATA))
    out = tmp_path / "out"
    config = tmp_path / "libs.toml"
    config.write_text("")
    code = gen_fetch(["--config", str(config), "--out", str(out), "--folder", f"aa={checkout}"])
    assert code == 0
    record = json.loads((out / "INDEX.json").read_text())["aa"]
    assert record["released"] is False
    assert not {"version", "wheel", "sha256"} & set(record)
    for path in out.rglob("*"):
        if path.is_file():
            assert str(checkout) not in path.read_text(encoding="utf-8")
    index, entries = catalog_of(out)
    assert index[0]["released"] is False and "version" not in index[0]
    assert entries[0]["other_names"] == ["twin name"]


def gen_fetch(argv):
    """Run the fetch tool with the arguments."""
    from test_fetch_sources import fetch

    return fetch.main(argv)


def test_library_without_assistant_json_keeps_old_form(tmp_path):
    """A folder with no assistant.json gives entries as before."""
    checkout = tmp_path / "c"
    (checkout / "python/pkg").mkdir(parents=True)
    (checkout / "python/pkg/__init__.pyi").write_bytes(STUB)
    out = tmp_path / "out"
    config = tmp_path / "libs.toml"
    config.write_text("")
    assert gen_fetch(["--config", str(config), "--out", str(out), "--folder", f"aa={checkout}"]) == 0
    assert not (out / "aa/assistant.json").exists()
    _, entries = catalog_of(out)
    assert entries[0]["summary_from_name"] is True and "other_names" not in entries[0]
