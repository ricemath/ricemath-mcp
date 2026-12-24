"""The copied sources of the pilot libraries are complete."""

from pathlib import Path

PILOT = Path(__file__).parent / "fixtures" / "pilot"


def test_each_pilot_library_has_a_pinned_commit_and_a_stub():
    rows = [line.split() for line in (PILOT / "COMMITS.txt").read_text().splitlines()]
    names = [repo.removeprefix("ricemath/ricemath-") for repo, _ in rows]
    assert sorted(names) == ["dimensional", "gum", "uncertain", "units-glue"]
    assert all(len(commit) == 40 for _, commit in rows)
    assert all(list((PILOT / name / "stubs").glob("*.pyi")) for name in names)
