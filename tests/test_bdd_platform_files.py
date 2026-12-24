"""Steps for tests/features/platform_files.feature."""

from pathlib import Path

from pytest_bdd import given, scenarios, then, when

scenarios("features/platform_files.feature")

ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = ROOT / ".github" / "workflows"


@given("the workflow files of this pure Python repository", target_fixture="state")
def _given_workflows():  # new step: names the folder under test
    return {}


@when("the files are listed and read")
def _when_read(state):  # new step: lists and reads the workflow files
    files = sorted(WORKFLOWS.glob("*.y*ml")) if WORKFLOWS.is_dir() else []
    state["names"] = [f.name for f in files]
    state["text"] = "\n".join(f.read_text() for f in files)


@then("release-ci.yml and wheels.yml are absent")
def _then_absent(state):  # new step: the two Rust-only files must not exist
    assert "release-ci.yml" not in state["names"]
    assert "wheels.yml" not in state["names"]


@then("no workflow calls platform-tests.yml or platform-wheels.yml")
def _then_no_calls(state):  # new step: the shared workflows are not called
    assert "platform-tests.yml" not in state["text"]
    assert "platform-wheels.yml" not in state["text"]


@then("no workflow names the runner macos-13 or macos-14")
def _then_no_retired(state):  # new step: retired runners are not named
    assert "macos-13" not in state["text"]
    assert "macos-14" not in state["text"]


@given("the file .gitattributes", target_fixture="attrs")
def _given_attrs():  # new step: reads the attributes file
    return (ROOT / ".gitattributes").read_text().splitlines()


@when("its rules are read")
def _when_rules(attrs):  # new step: the rules are already read
    assert attrs


@then("all files use text=auto with eol=lf")
def _then_lf(attrs):  # new step: the catch-all rule sets LF
    assert "* text=auto eol=lf" in attrs
