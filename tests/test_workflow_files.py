"""Tests for the GitHub workflow files: valid YAML, steps with run or uses, and the pull request fallback."""

import os
import stat
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github" / "workflows"
PROPOSE = WORKFLOWS / "propose-libraries.yml"

OLD_RUN_TEXT = (
    '"$HOME/.local/share/ricemath-mcp-env/bin/python" tools/new_libraries.py --write --report "$RUNNER_TEMP/report.md"'
)


def load_steps(path: Path) -> list:
    """Return every job step of a workflow file, parsed with a YAML parser."""
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    steps = []
    for job in (data or {}).get("jobs", {}).values():
        steps.extend(job.get("steps", []))
    return steps


def find_step(name: str) -> dict:
    """Return the named step of the propose-libraries workflow."""
    for step in load_steps(PROPOSE):
        if step.get("name") == name:
            return step
    raise AssertionError(f"no step named {name!r}")


def steps_missing_run_or_uses(steps: list) -> list:
    """Return the steps that have neither run nor uses."""
    return [s for s in steps if "run" not in s and "uses" not in s]


def test_every_workflow_file_is_valid_yaml_and_each_step_has_run_or_uses() -> None:
    files = sorted(WORKFLOWS.glob("*.yml")) + sorted(WORKFLOWS.glob("*.yaml"))
    assert files, "no workflow files found"
    for path in files:
        steps = load_steps(path)
        assert steps_missing_run_or_uses(steps) == [], f"step without run or uses in {path.name}"


def test_old_unquoted_run_text_fails_the_check() -> None:
    old_yaml = (
        "jobs:\n  propose:\n    steps:\n      - name: Look for new libraries\n"
        f"        run: {OLD_RUN_TEXT}\n"
    )
    with pytest.raises(yaml.YAMLError):
        yaml.safe_load(old_yaml)


def test_step_without_run_or_uses_fails_the_check() -> None:
    bad = yaml.safe_load("jobs:\n  j:\n    steps:\n      - name: nothing here\n")
    steps = bad["jobs"]["j"]["steps"]
    assert steps_missing_run_or_uses(steps) == steps


def fake_bin(tmp: Path, gh_body: str) -> Path:
    """Write fake git and gh programs into a bin folder and return the folder."""
    bin_dir = tmp / "bin"
    bin_dir.mkdir()
    git = bin_dir / "git"
    git.write_text("#!/bin/bash\nexit 0\n", encoding="utf-8")
    gh = bin_dir / "gh"
    gh.write_text("#!/bin/bash\n" + gh_body, encoding="utf-8")
    for prog in (git, gh):
        prog.chmod(prog.stat().st_mode | stat.S_IEXEC)
    return bin_dir


def run_open_step(tmp: Path, gh_body: str) -> subprocess.CompletedProcess:
    """Run the script of the open-or-update step with fake git and gh."""
    script = find_step("Open or update the pull request")["run"]
    script_file = tmp / "step.sh"
    script_file.write_text(script, encoding="utf-8")
    runner = tmp / "runner"
    runner.mkdir()
    (runner / "report.md").write_text("report text\n", encoding="utf-8")
    summary = tmp / "summary.md"
    env = {
        "PATH": f"{fake_bin(tmp, gh_body)}:{os.environ['PATH']}",
        "RUNNER_TEMP": str(runner),
        "GITHUB_REPOSITORY": "ricemath/ricemath-mcp",
        "GITHUB_STEP_SUMMARY": str(summary),
        "GITHUB_ENV": str(tmp / "env.txt"),
        "HOME": str(tmp),
    }
    return subprocess.run(
        ["bash", "-e", str(script_file)], env=env, capture_output=True, text=True, check=False, cwd=tmp
    )


def test_refused_pull_request_ends_with_success_and_summary(tmp_path: Path) -> None:
    gh_body = (
        'if [ "$1" = "pr" ] && [ "$2" = "view" ]; then exit 1; fi\n'
        'echo "GraphQL: GitHub Actions is not permitted to create or approve pull requests (createPullRequest)" >&2\n'
        "exit 1\n"
    )
    result = run_open_step(tmp_path, gh_body)
    assert result.returncode == 0, result.stderr
    summary = (tmp_path / "summary.md").read_text(encoding="utf-8")
    assert "https://github.com/ricemath/ricemath-mcp/compare/main...propose-libraries" in summary
    assert "report text" in summary


def test_other_pull_request_error_fails_the_step(tmp_path: Path) -> None:
    gh_body = (
        'if [ "$1" = "pr" ] && [ "$2" = "view" ]; then exit 1; fi\n'
        'echo "HTTP 500: server error" >&2\n'
        "exit 1\n"
    )
    result = run_open_step(tmp_path, gh_body)
    assert result.returncode != 0
    assert not (tmp_path / "summary.md").exists()
