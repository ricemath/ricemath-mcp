"""Tests of tools/new_libraries.py with a fake index. No test uses the network."""

import importlib.util
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("new_libraries", ROOT / "tools" / "new_libraries.py")
assert _spec is not None and _spec.loader is not None
nl = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(nl)

PAGES = {
    "README.md": "covers 1 libraries with 10 mathematical functions. An assistant can call 8 of them. The other 2 can only.",
    "python/README.md": "covers 1 libraries with 10 mathematical functions. An assistant can call 8 of them. The other 2 can only.",
    ".actor/actor.json": "MCP server for 1 libraries. An assistant can call 7 of the 10 mathematical functions. The other 3 can only.",
    ".actor/README.md": "has 1 libraries with 10 functions. An assistant can call 7 of them. It can search and describe the other 3, x",
    "docs/apify-readme-short.md": "has 1 libraries with 10 functions. An assistant can call 7 of them. It can search and describe the other 3, x",
    "tests/test_callable_counts.py": "    assert total == 10\n",
}


def make_root(tmp_path: Path) -> Path:
    """Make a small repository tree with one library."""
    (tmp_path / "tools").mkdir(parents=True)
    (tmp_path / "python").mkdir()
    (tmp_path / "tools/libraries.toml").write_text('[aa]\npackage = "pyrmathaa"\nversion = "0.1.0"\ntitle = "A"\n')
    (tmp_path / "python/pyproject.toml").write_text('x = 1\nall = ["pyrmathaa==0.1.0"]\ny = 2\n')
    for name, text in PAGES.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    return tmp_path


def meta(version="0.2.0", url="https://github.com/ricemath/x", yanked=False, summary="Sum"):
    """Return a fake PyPI answer."""
    return {
        "info": {"summary": summary, "project_urls": {"Source": url}},
        "releases": {version: [{"yanked": yanked}]},
    }


def fake_index(monkeypatch, packages: dict, silent=()):
    """Serve the fake packages from a dictionary."""

    def fetch(url, accept=None):
        for name in silent:
            if f"/{name}/" in url:
                raise OSError("down")
        for name, data in packages.items():
            if url.endswith(f"/pypi/{name}/json"):
                return json.dumps(data).encode()
        raise OSError("no such address")

    monkeypatch.setattr(nl, "fetch_bytes", fetch)


def fake_steps(monkeypatch, per):
    """Replace the steps that need the repository tools."""
    calls = []
    monkeypatch.setattr(nl, "fetch_library", lambda root, key: calls.append(key))
    monkeypatch.setattr(nl, "generate", lambda root: None)
    monkeypatch.setattr(
        nl, "count_numbers", lambda root: {"libs": 2, "funcs": 30, "local": 20, "hosted": 18, "per": per}
    )
    return calls


def names_file(tmp_path: Path, *names: str) -> str:
    """Write a names file and return its path."""
    path = tmp_path / "names.txt"
    path.write_text("\n".join(names) + "\n")
    return str(path)


def snapshot(root: Path) -> dict:
    """Return the bytes of all files of a tree."""
    return {str(p): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


def test_new_package_changes_list_pins_and_numbers(tmp_path, monkeypatch, capsys):
    """Given one new package, when run with --write, then list, pins and page numbers agree."""
    root = make_root(tmp_path / "r")
    fake_index(monkeypatch, {"pyrmathbb": meta("1.0", summary="Bee")})
    calls = fake_steps(monkeypatch, {"bb": 5})
    code = nl.main(["--names", names_file(tmp_path, "pyrmathbb"), "--write"], root)
    assert code == 0 and calls == ["bb"]
    config = nl.load_config(root / "tools/libraries.toml")
    assert config["bb"] == {"package": "pyrmathbb", "version": "1.0", "title": "Bee"}
    assert '"pyrmathaa==0.1.0", "pyrmathbb==1.0"' in (root / "python/pyproject.toml").read_text()
    assert (
        "covers 2 libraries with 30 mathematical functions. An assistant can call 20 of them. The other 10"
        in (root / "README.md").read_text()
    )
    assert "call 18 of the 30" in (root / ".actor/actor.json").read_text()
    assert "assert total == 30" in (root / "tests/test_callable_counts.py").read_text()
    assert "pyrmathbb" in capsys.readouterr().out


def test_newer_version_sets_version_and_pin(tmp_path, monkeypatch):
    """Given a newer version, when run with --write, then the version and the pin change."""
    root = make_root(tmp_path / "r")
    fake_index(monkeypatch, {"pyrmathaa": meta("0.1.3")})
    fake_steps(monkeypatch, {"aa": 5})
    assert nl.main(["--names", names_file(tmp_path, "pyrmathaa"), "--write"], root) == 0
    assert 'version = "0.1.3"' in (root / "tools/libraries.toml").read_text()
    assert '"pyrmathaa==0.1.3"' in (root / "python/pyproject.toml").read_text()


def test_yanked_release_is_left_out(tmp_path, monkeypatch, capsys):
    """Given a package whose only newer release is yanked, when run, then it is not proposed."""
    root = make_root(tmp_path / "r")
    packages = {
        "pyrmathaa": {**meta("0.9.0", yanked=True), "releases": {"0.1.0": [{}], "0.9.0": [{"yanked": True}]}},
        "pyrmathcc": meta("1.0", yanked=True),
    }
    fake_index(monkeypatch, packages)
    before = snapshot(root)
    assert nl.main(["--names", names_file(tmp_path, "pyrmathaa", "pyrmathcc"), "--write"], root) == 0
    assert snapshot(root) == before
    assert "no release that is not yanked" in capsys.readouterr().out


def test_foreign_package_is_left_out_and_named(tmp_path, monkeypatch, capsys):
    """Given a package outside github.com/ricemath, when run, then it is left out and named."""
    root = make_root(tmp_path / "r")
    fake_index(
        monkeypatch,
        {
            "pyrmathevil": meta(url="https://github.com/ricemathx/evil"),
            "pyrmathnone": {"info": {}, "releases": {"1.0": [{}]}},
        },
    )
    before = snapshot(root)
    assert nl.main(["--names", names_file(tmp_path, "pyrmathevil", "pyrmathnone"), "--write"], root) == 0
    out = capsys.readouterr().out
    assert "`pyrmathevil`: repository is not under github.com/ricemath" in out
    assert "`pyrmathnone`" in out
    assert snapshot(root) == before


def test_package_that_does_not_answer_is_reported(tmp_path, monkeypatch, capsys):
    """Given a package that does not answer, when run, then it is reported and the exit code is 0."""
    root = make_root(tmp_path / "r")
    fake_index(monkeypatch, {}, silent=("pyrmathdown",))
    assert nl.main(["--names", names_file(tmp_path, "pyrmathdown")], root) == 0
    assert "`pyrmathdown`: OSError" in capsys.readouterr().out


def test_nothing_new_changes_no_file(tmp_path, monkeypatch):
    """Given an index with nothing new, when run with --write, then no file changes and the code is 0."""
    root = make_root(tmp_path / "r")
    fake_index(monkeypatch, {"pyrmathaa": meta("0.1.0")})
    calls = fake_steps(monkeypatch, {})
    before = snapshot(root)
    assert nl.main(["--names", names_file(tmp_path, "pyrmathaa"), "--write"], root) == 0
    assert snapshot(root) == before and calls == []


def test_library_with_no_callable_function_is_not_added(tmp_path, monkeypatch, capsys):
    """Given a new library with 0 callable functions, when run with --write, then it is not added and named."""
    root = make_root(tmp_path / "r")
    fake_index(monkeypatch, {"pyrmathzero": meta("1.0")})
    fake_steps(monkeypatch, {"zero": 0})
    assert nl.main(["--names", names_file(tmp_path, "pyrmathzero"), "--write"], root) == 0
    assert "zero" not in (root / "tools/libraries.toml").read_text()
    assert "`pyrmathzero`: 0 callable functions" in capsys.readouterr().out


def test_two_runs_give_the_same_bytes(tmp_path, monkeypatch):
    """Given the same index, when run twice with --write, then the files have the same bytes."""
    root = make_root(tmp_path / "r")
    fake_index(monkeypatch, {"pyrmathbb": meta("1.0")})
    fake_steps(monkeypatch, {"bb": 5})
    args = ["--names", names_file(tmp_path, "pyrmathbb"), "--write"]
    nl.main(args, root)
    first = snapshot(root)
    nl.main(args, root)
    assert snapshot(root) == first


def test_simple_index_is_read_once(monkeypatch):
    """Given the simple index, when read, then only names that start with pyrmath come back."""
    seen = []

    def fetch(url, accept=None):
        seen.append((url, accept))
        return json.dumps({"projects": [{"name": "pyrmathb"}, {"name": "requests"}, {"name": "pyrmatha"}]}).encode()

    monkeypatch.setattr(nl, "fetch_bytes", fetch)
    assert nl.read_index_names("https://pypi.org") == ["pyrmatha", "pyrmathb"]
    assert seen == [("https://pypi.org/simple/", "application/vnd.pypi.simple.v1+json")]


def test_number_places_match_the_real_pages():
    """Given the real pages, when the patterns run, then each place is found once."""
    for name, pattern, _template in nl.NUMBER_PLACES:
        assert len(re.findall(pattern, (ROOT / name).read_text(encoding="utf-8"))) == 1, name


def test_workflow_permissions_pins_and_no_merge_publish_deploy():
    """Given the workflow, when read, then it has two write permissions, pinned actions and no merge or deploy."""
    text = (ROOT / ".github/workflows/propose-libraries.yml").read_text(encoding="utf-8")
    assert text.count("contents: write") == text.count("pull-requests: write") == 1
    top, job = text.split("jobs:", 1)
    assert "write" not in top and "    permissions:\n      contents: write\n      pull-requests: write\n" in job
    uses = re.findall(r"uses:\s*(\S+)", text)
    assert uses and all(re.fullmatch(r"[\w./-]+@[0-9a-f]{40}", u) for u in uses)
    for word in ("merge", "publish", "deploy", "release", "twine", "upload"):
        assert word not in text.lower(), word
    assert "schedule:" in text and "workflow_dispatch:" in text and "tools/gate.sh" in text
    assert "${{ github.event" not in text


def test_trusted_name_without_address_is_proposed(tmp_path, monkeypatch):
    """Given a local package index with nufft and no repository address, then new_libraries.py proposes it."""
    fake_index(monkeypatch, {"pyrmathnufft": {"info": {"summary": "N"}, "releases": {"0.1.0": [{}]}}})
    found = nl.inspect(["pyrmathnufft"], {}, "http://127.0.0.1:9")
    assert [r["package"] for r in found["new"]] == ["pyrmathnufft"]
    assert found["left_out"] == []


def test_trusted_name_with_foreign_owner_is_left_out_and_reported(tmp_path, monkeypatch):
    """Given a name of the list with a repository address of another owner, then it is left out and the report says why."""
    fake_index(monkeypatch, {"pyrmathnufft": meta(url="https://github.com/someone/nufft")})
    found = nl.inspect(["pyrmathnufft"], {}, "http://127.0.0.1:9")
    assert found["new"] == []
    assert found["left_out"] == [("pyrmathnufft", "repository is not under github.com/ricemath")]
    assert "repository is not under github.com/ricemath" in nl.report_text(found, [], False)


def test_unknown_name_without_address_is_left_out(tmp_path, monkeypatch):
    """Given an unknown name with no address, then it is left out."""
    fake_index(monkeypatch, {"pyrmathzzz": {"info": {}, "releases": {"1.0": [{}]}}})
    found = nl.inspect(["pyrmathzzz"], {}, "http://127.0.0.1:9")
    assert found["new"] == []
    assert found["left_out"] == [("pyrmathzzz", "no repository address and not in TRUSTED_NAMES")]
