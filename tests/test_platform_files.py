"""The shared platform workflows do not apply here; line ends are LF."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_shared_platform_workflows_do_not_apply_and_no_retired_macos_runner():
    files = [p for p in (ROOT / ".github" / "workflows").glob("*") if p.is_file()]
    names = {p.name for p in files}
    text = "".join(p.read_text() for p in files)
    assert not names & {"release-ci.yml", "wheels.yml"}
    assert "platform-tests.yml" not in text
    assert "platform-wheels.yml" not in text
    assert "macos-13" not in text
    assert "macos-14" not in text


def test_gitattributes_sets_lf_for_all_text():
    lines = (ROOT / ".gitattributes").read_text().splitlines()
    assert "* text=auto eol=lf" in [line.strip() for line in lines]
