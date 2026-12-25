# Skill file for assistants with a shell

The folder `skills/ricemath/` teaches an assistant to use the command `ricemath`. It needs no server.
`SKILL.md` has the rules and five examples. `reference/` has one file for each library. `tools/gen_skill.py` makes
the reference files from the catalog. `tools/gen_skill.py --check` is in the gate.

## Where to put the folder

Facts of 2026-12-25.

- Claude Code: `~/.claude/skills/ricemath/` for all projects, or `.claude/skills/ricemath/` in one project.
- OpenClaw: `<workspace>/skills/` or `~/.agents/skills/`.
- Hermes: `skills/<category>/ricemath/`.

Copy the whole folder, so that `SKILL.md` and `reference/` stay together. The command `ricemath` must be on the PATH.
