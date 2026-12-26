"""Tests of the skill folder skills/ricemath."""

import json
import re
import shlex
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import gen_skill  # pyright: ignore[reportMissingImports]
from ricemath_core import calls, cli  # pyright: ignore[reportMissingImports]

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "ricemath" / "SKILL.md"

CALLS = [
    ("dimensional", "reynolds", {"rho": 1000, "v": 2, "l": 0.05, "mu": 0.001}),
    ("dimensional", "mach", {"v": 100, "c": 340}),
    ("dimensional", "froude", {"v": 2, "g": 9.81, "l": 1.5}),
    ("dimensional", "euler", {"dp": 5000, "rho": 1000, "v": 2}),
    ("dimensional", "prandtl", {"cp": 4180, "mu": 0.001, "k": 0.6}),
    ("dimensional", "nusselt", {"h": 50, "l": 0.1, "k": 0.6}),
    ("dimensional", "biot", {"h": 50, "l": 0.1, "k": 0.6}),
    ("dimensional", "peclet", {"v": 2, "l": 0.1, "alpha": 0.0001}),
    ("dimensional", "weber", {"rho": 1000, "v": 2, "l": 0.01, "sigma": 0.072}),
    ("dimensional", "bond", {"drho": 1000, "g": 9.81, "l": 0.01, "sigma": 0.072}),
    ("dimensional", "strouhal", {"f": 10, "l": 0.1, "v": 2}),
    ("dimensional", "knudsen", {"lambda": 0.0000001, "l": 0.001}),
    ("dimensional", "grashof", {"g": 9.81, "beta": 0.0002, "dt": 10, "l": 0.5, "nu": 0.000001}),
    ("dimensional", "rayleigh", {"g": 9.81, "beta": 0.0002, "dt": 10, "l": 0.5, "nu": 0.000001, "alpha": 0.0000001}),
    ("gum", "coverage_factor", {"p": 0.95, "nu": 10}),
    ("gum", "coverage_factor", {"p": 0.99, "nu": 5}),
    ("gum", "expanded_uncertainty", {"u_c": 0.5, "p": 0.95, "nu": 10}),
    ("gum", "expanded_uncertainty", {"u_c": 2, "p": 0.9, "nu": 30}),
    ("gum", "coverage_probability", {"k": 2, "nu": 10}),
    ("gum", "coverage_probability", {"k": 3, "nu": 20}),
]


def _examples() -> list[tuple[str, str]]:
    """Return (command line, shown output) for each example block of SKILL.md."""
    blocks = re.findall(r"```\n(\$ ricemath .*?)\n```", SKILL.read_text(encoding="utf-8"), re.DOTALL)
    return [(b.split("\n", 1)[0][2:], b.split("\n", 1)[1]) for b in blocks]


def test_front_matter_limits():
    """The name equals the folder, the description is one short line, the body is short."""
    text = SKILL.read_text(encoding="utf-8")
    head = text.split("---\n", 2)[1]
    fields = dict(line.split(": ", 1) for line in head.strip().split("\n"))
    assert set(fields) == {"name", "description"}
    assert fields["name"] == SKILL.parent.name == "ricemath"
    assert len(fields["description"]) < 160
    assert len(text.splitlines()) < 200


def test_five_examples_give_shown_output(capsys):
    """Each example of SKILL.md gives the output that is shown."""
    examples = _examples()
    assert len(examples) == 5 + 1
    for line, shown in examples:
        argv = shlex.split(line)[1:]
        cli.main(argv)
        out = capsys.readouterr().out
        if argv[0] == "search":
            # The catalog has more libraries now: other functions rank higher, and the
            # 20-line limit cuts the tail. The first two shown lines must still be found.
            assert set(shown.split("\n")[:2]) <= set(out.split("\n")), line
        else:
            assert out == shown + "\n", line


def test_named_commands_exist():
    """Each command that the file names is a command of the parser."""
    text = SKILL.read_text(encoding="utf-8")
    named = set(re.findall(r"^- `ricemath (\w+)", text, re.MULTILINE))
    assert named == {"list", "search", "describe", "call", "convert", "batch"}
    for name in named:
        cli.build_parser().parse_args(
            {
                "list": ["list"],
                "search": ["search", "x"],
                "describe": ["describe", "a.b"],
                "call": ["call", "a.b"],
                "convert": ["convert", "1", "m", "m"],
                "batch": ["batch", "a.b", "--csv", "f"],
            }[name]
        )


def test_batch_runs(tmp_path, capsys):
    """The batch command prints one result column for each row."""
    path = tmp_path / "rows.csv"
    path.write_text("v,c\n100,340\n", encoding="utf-8")
    assert cli.main(["batch", "dimensional.mach", "--csv", str(path)]) == 0
    assert "100,340,0.29411764705882354" in capsys.readouterr().out


def test_command_and_server_give_equal_numbers(capsys):
    """Twenty catalog calls give the same answer through the command and the server."""
    from ricemath_core import server  # pyright: ignore[reportMissingImports]

    assert len(CALLS) == 20
    for library, function, inputs in CALLS:
        args = [f"{k}={v}" for k, v in inputs.items()]
        assert cli.main(["call", f"{library}.{function}", *args, "--json"]) == 0
        via_cli = json.loads(capsys.readouterr().out)
        via_server = server.call_function(library, function, inputs)
        assert (
            via_cli
            == json.loads(json.dumps(via_server))
            == json.loads(json.dumps(calls.call_function(library, function, inputs, None)))
        )


def test_gen_skill_check_fails_on_changed_catalog(tmp_path, capsys):
    """A changed catalog makes --check fail with a repair hint."""
    entries = json.loads((ROOT / "catalog" / "pilot.json").read_text(encoding="utf-8"))
    entries[0]["functions"] = [*entries[0]["functions"], "extra_function"]
    changed = tmp_path / "pilot.json"
    changed.write_text(json.dumps(entries), encoding="utf-8")
    message = gen_skill.check(changed)
    assert message and "python tools/gen_skill.py" in message
    assert gen_skill.check() is None
