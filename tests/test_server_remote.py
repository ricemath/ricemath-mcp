"""The release check accepts the hosted remote and names each wrong field. It reads files only."""

import json
from pathlib import Path

from test_check_release import ROOT, copy_release_files, load_check


def write_server(root: Path, mutate) -> Path:
    """Write a copy of server.json with the mutate function applied and return the root folder."""
    path = root / "python" / "server.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    mutate(data)
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return root


def remote_problems(tmp_path: Path, mutate) -> list[str]:
    """Return the server.json problems of a copy that the mutate function changed."""
    root = write_server(copy_release_files(tmp_path), mutate)
    return load_check().check_server_json(root)


def test_server_json_remote_is_accepted():
    """Given server.json, when tools/check_release.py runs, then it accepts the remote."""
    assert load_check().check_server_json(ROOT) == []


def test_remote_has_the_schema_fields():
    """Given server.json, when the test reads the remote, then it has the type, url, variable and secret header."""
    data = json.loads((ROOT / "python" / "server.json").read_text(encoding="utf-8"))
    remote = data["remotes"][0]
    assert remote["type"] == "streamable-http"
    assert remote["url"] == "https://{apify_username}--ricemath-mcp.apify.actor/mcp"
    assert remote["variables"]["apify_username"]["isRequired"] is True
    header = remote["headers"][0]
    assert header["name"] == "Authorization"
    assert header["isRequired"] is True
    assert header["isSecret"] is True


def test_http_remote_fails_and_names_the_url(tmp_path):
    """Given a remote with http, when the check runs, then it fails and names the url field."""
    problems = remote_problems(
        tmp_path, lambda d: d["remotes"][0].update(url="http://{apify_username}--ricemath-mcp.apify.actor/mcp")
    )
    assert any("remotes[0].url" in p and "https" in p for p in problems)


def test_wrong_remote_type_fails_and_names_the_type(tmp_path):
    """Given a remote with another type, when the check runs, then it names the type field."""
    problems = remote_problems(tmp_path, lambda d: d["remotes"][0].update(type="sse"))
    assert any("remotes[0].type" in p for p in problems)


def test_header_without_secret_mark_fails_and_names_the_field(tmp_path):
    """Given the Authorization header with no secret mark, when the check runs, then it names isSecret."""

    def drop_mark(d):
        del d["remotes"][0]["headers"][0]["isSecret"]

    problems = remote_problems(tmp_path, drop_mark)
    assert any("remotes[0].headers[0].isSecret" in p for p in problems)


def test_token_like_value_fails_and_names_the_field(tmp_path):
    """Given a header value that looks like a real Apify token, when the check runs, then it names that value."""
    fake = "apify_api_" + "A" * 36
    problems = remote_problems(tmp_path, lambda d: d["remotes"][0]["headers"][0].update(value=f"Bearer {fake}"))
    assert any("remotes[0].headers[0].value" in p for p in problems)
    assert not any(fake in p for p in problems)


def test_real_user_name_in_url_fails_and_names_the_url(tmp_path):
    """Given a url with a real user name, when the check runs, then it names the url field."""
    problems = remote_problems(
        tmp_path, lambda d: d["remotes"][0].update(url="https://kevinrice--ricemath-mcp.apify.actor/mcp")
    )
    assert any("remotes[0].url" in p and "user name" in p for p in problems)


def test_hosted_only_without_packages_passes(tmp_path):
    """Given a hosted remote and no packages list, when the check runs, then it accepts the file."""

    def drop_packages(d):
        del d["packages"]

    assert remote_problems(tmp_path, drop_packages) == []


def test_no_packages_and_no_remotes_fails(tmp_path):
    """Given neither packages nor remotes, when the check runs, then it fails and names server.json."""

    def drop_both(d):
        del d["packages"]
        del d["remotes"]

    problems = remote_problems(tmp_path, drop_both)
    assert any("python/server.json" in p and "packages" in p for p in problems)


def test_release_doc_has_both_forms():
    """Given docs/release.md, when the test reads it, then it has the steps for both forms, with and without the package."""
    text = (ROOT / "docs" / "release.md").read_text(encoding="utf-8")
    assert "remotes" in text
    assert "without the PyPI package" in text
    assert "`packages`" in text
    assert "tools/check_release.py" in text
