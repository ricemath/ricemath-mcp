"""The catalog generator writes one entry for each specification file."""

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).parent.parent
PILOT = ROOT / "tests" / "fixtures" / "pilot"


def load_tool(name: str):
    """Load a script of tools/ as a module."""
    spec = importlib.util.spec_from_file_location(name, ROOT / "tools" / f"{name}.py")
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


gen = load_tool("gen_catalog")


def test_one_entry_per_spec_file():
    entries = gen.build_entries()
    spec_entries = [e for e in entries if e["kind"] == "spec"]
    spec_files = [p for lib in ("dimensional", "gum", "units-glue") for p in (PILOT / lib / "spec").glob("*.yaml")]
    assert len(spec_files) == 44
    assert len(spec_entries) == len(spec_files)
    keys = [(e["library"], e["name"]) for e in entries]
    assert keys == sorted(keys)


def test_uncertain_has_one_entry_for_each_public_function():
    entries = [e for e in gen.build_entries() if e["library"] == "uncertain"]
    assert {e["name"] for e in entries} >= {"covariance", "correlation", "erf", "monte_carlo"}
    assert all(e["kind"] == "stub" and not e["name"].startswith("_") for e in entries)
    assert len(entries) == len({e["name"] for e in entries})


def test_input_with_no_unit_gives_null():
    entries = gen.build_entries()
    assert all("unit" in e for e in entries)
    assert all(e["unit"] is None for e in entries)


def test_committed_file_is_the_generated_text():
    assert (ROOT / "catalog" / "pilot.json").read_text(encoding="utf-8") == gen.render()
    assert len(json.loads(gen.render())) == gen.count_sources()
