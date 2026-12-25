"""The drift check fails when a specification changes and the catalog is not regenerated."""

import shutil
from pathlib import Path

from test_gen_catalog import PILOT, gen

CATALOG = Path(__file__).parent.parent / "catalog" / "pilot.json"


def copy_pilot(tmp_path: Path) -> Path:
    """Copy the pilot sources to a scratch folder."""
    target = tmp_path / "pilot"
    shutil.copytree(PILOT, target)
    return target


def test_unchanged_sources_pass():
    assert gen.check() is None


def test_changed_spec_byte_fails_with_regenerate_catalog(tmp_path):
    pilot = copy_pilot(tmp_path)
    spec = next((pilot / "gum" / "spec").glob("*.yaml"))
    spec.write_text(spec.read_text(encoding="utf-8").replace("summary: ", "summary: X", 1), encoding="utf-8")
    assert gen.check(pilot, CATALOG) == "regenerate catalog"


def test_extra_spec_file_fails_the_count(tmp_path):
    pilot = copy_pilot(tmp_path)
    first = next((pilot / "gum" / "spec").glob("*.yaml"))
    (first.parent / "zz_extra.yaml").write_text(first.read_text(encoding="utf-8"), encoding="utf-8")
    assert gen.count_sources(pilot) != gen.count_sources(PILOT)
    assert gen.count_sources(pilot) != len(gen.json.loads(CATALOG.read_text(encoding="utf-8")))
    assert gen.check(pilot, CATALOG) == "regenerate catalog"


def test_missing_catalog_fails(tmp_path):
    assert gen.check(PILOT, tmp_path / "none.json") == "regenerate catalog"
