"""Checks for the Apify actor files and their agreement with hosted mode."""

import json
import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python"))

from ricemath_core import catalog, withdrawn  # pyright: ignore[reportMissingImports]
from ricemath_core.apify_standby import TOOL_CLASS  # pyright: ignore[reportMissingImports]


def test_actor_config_matches_catalog_and_standby_files():
    """Given the actor config, when checked, then its required values and catalog counts match."""
    config = json.loads((ROOT / ".actor" / "actor.json").read_text(encoding="utf-8"))
    assert config["actorSpecification"] == 1
    assert config["name"] == "ricemath-mcp"
    assert config["title"] == "RiceMath MCP Server"
    assert config["version"] == "0.1"
    assert config["usesStandbyMode"] is True
    assert config["webServerMcpPath"] == "/mcp"
    assert config["dockerfile"] == "./Dockerfile"
    assert config["dockerContextDir"] == ".."
    assert config["minMemoryMbytes"] == 512
    assert config["maxMemoryMbytes"] == 2048
    desc = config["description"]
    assert str(len(catalog.index())) in desc
    assert str(sum(row["functions"] for row in catalog.index())) in desc
    withdrawn.set_hosted(True)  # the actor runs in the hosted mode, which hides the withdrawn functions
    catalog.clear_caches()
    try:
        hosted_callable = sum(row["callable"] for row in catalog.index())
    finally:
        withdrawn.set_hosted(False)
        catalog.clear_caches()
    assert f"call {hosted_callable} of" in desc
    assert "can only be searched and described" in desc
    assert "tested against published values" in desc
    assert "verified" not in desc.lower() and "certified" not in desc.lower()


def test_dockerfile_paths_and_catalog_package_data_exist():
    """Given the Dockerfile, when its source paths are checked, then each exists and catalog data ships."""
    docker = (ROOT / ".actor" / "Dockerfile").read_text(encoding="utf-8")
    for source in re.findall(r"^COPY\s+(\S+)", docker, re.MULTILINE):
        assert (ROOT / source).exists()
    assert "python:3.12-slim" in docker
    assert "--only-binary=:all:" in docker
    assert "[all,apify]" in docker
    assert "USER ricemath" in docker
    assert "ricemath_core.apify_standby" in docker
    project = tomllib.loads((ROOT / "python" / "pyproject.toml").read_text(encoding="utf-8"))
    assert "catalog/*.json" in project["tool"]["setuptools"]["package-data"]["ricemath_core"]
    assert (ROOT / "python" / "ricemath_core" / "catalog" / "index.json").is_file()


def test_apify_page_names_every_event_class_and_environment_variable():
    """Given the Apify page, when it is checked against hosted code, then classes and variables are named."""
    page = (ROOT / "docs" / "apify.md").read_text(encoding="utf-8")
    for event in set(TOOL_CLASS.values()):
        assert f"`{event}`" in page
    sources = ("apify_standby.py", "hosted_workers.py")
    code = "\n".join((ROOT / "python" / "ricemath_core" / name).read_text(encoding="utf-8") for name in sources)
    variables = set(re.findall(r'"((?:ACTOR|APIFY|RICEMATH)_[A-Z0-9_]+)"', code))
    for variable in variables:
        assert variable in page


def test_actor_readme_matches_hosted_mode():
    """Given the page of the Actor, when read, then its counts, its tools and its state are those of the hosted mode."""
    text = (ROOT / ".actor" / "README.md").read_text(encoding="utf-8")
    config = json.loads((ROOT / ".actor" / "actor.json").read_text(encoding="utf-8"))
    libraries, hosted_callable, functions, others = re.findall(r"\d+", config["description"])
    assert f"{libraries} libraries with {functions} functions" in text
    assert f"call {hosted_callable} of them" in text and f"other {others}" in text
    for name in re.findall(r"^\| `(\w+)` \|", text, re.MULTILINE):
        assert name in TOOL_CLASS
    assert "YOUR-USERNAME--ricemath-mcp.apify.actor/mcp" in text
    assert "under construction" not in text.lower()


def test_short_page_fits_the_console_field_and_has_the_hosted_counts():
    """Given the short page, when measured with CRLF line ends, then it fits 2000 characters and its counts are right."""
    text = (ROOT / "docs" / "apify-readme-short.md").read_text(encoding="utf-8")
    assert len(text.replace("\n", "\r\n")) <= 2000
    config = json.loads((ROOT / ".actor" / "actor.json").read_text(encoding="utf-8"))
    libraries, hosted_callable, functions, others = re.findall(r"\d+", config["description"])
    assert f"{libraries} libraries with {functions} functions" in text
    assert f"call {hosted_callable} of them" in text and f"other {others}" in text
