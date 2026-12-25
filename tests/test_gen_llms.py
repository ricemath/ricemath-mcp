"""llms.txt is generated from the catalog and covered by the drift check."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))

from ricemath_core import catalog as core  # pyright: ignore[reportMissingImports]
from test_gen_catalog import ROOT, load_tool

llms = load_tool("gen_llms")


def test_one_line_per_library():
    text = llms.render()
    libraries = {e["library"] for e in json.loads((ROOT / "catalog" / "pilot.json").read_text(encoding="utf-8"))}
    assert libraries == {"dimensional", "gum", "uncertain", "units-glue"}
    libraries = {row["library"] for row in core.index()}
    assert len(libraries) == 73
    lines = [line for line in text.splitlines() if line.startswith("- [")]
    assert len(lines) == len(libraries)
    for library in libraries:
        assert len([line for line in lines if line.startswith(f"- [{library}]")]) == 1


def test_committed_llms_txt_has_no_drift():
    assert llms.check() is None


def test_changed_llms_txt_fails(tmp_path: Path):
    changed = tmp_path / "llms.txt"
    changed.write_text(llms.render() + "x\n", encoding="utf-8")
    assert llms.check(llms.CATALOG, changed) == "regenerate llms.txt"
