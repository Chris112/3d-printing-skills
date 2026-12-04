# 3D printing skill

An agent skill for designing 3D prints as code for a Bambu Lab printer: boxes and lids,
multi-colour relief art, parts modelled from a reference image. It builds the model, checks each
change on the actual print file, has a fresh reviewer critique it, and hands you a project to open
in Bambu Studio. It ends at the print.

It is a plain [Agent Skill](https://agentskills.io) (a `SKILL.md` with references and scripts), so
it works with Claude Code, Codex and other agents that load skills, on Windows, macOS and Linux.

## Get started

Paste this into your agent:

```
Clone https://github.com/Chris112/3d-printing-skills and copy its 3d-printing folder into your skills folder. Then read references/setup.md in that copy and set the skill up with me.
```

It follows [`3d-printing/references/setup.md`](3d-printing/references/setup.md): it checks for
Python, Bambu Studio and Blender, installs what is missing with your say-so, and writes your
printer, folders and stock to `~/.3d-printing/profile.md`. That file is yours and sits outside the
skill, so updating the skill never touches it.

Then ask for a print, for example: "Design a two-colour name plate that says MAX, 120 × 40 mm."
Plain single-colour parts, such as a box with a lid, also use the separate
[bambu-studio-ai](https://github.com/heyixuan2/bambu-studio-ai) skill; setup offers to install it.

To install by hand instead, clone the repository, copy its `3d-printing` folder into the skills
folder, restart your agent and ask: "Set up the 3d-printing skill."

| Agent | Skills folder |
|---|---|
| Claude Code | `~/.claude/skills/` |
| Codex and others using the shared convention | `~/.agents/skills/` |

## What you need

- An agent that runs shell commands and reads images. One with subagents gives the best critique.
- Python 3.12, Bambu Studio 2.9.2 or later, and Blender for close-up renders. Setup installs them.
- A Bambu Lab printer. The skill was written on an H2C; setup lists what to adjust for another
  model.

## What has been tested

| System | Script tests | Building and checking a design | Slicing through Bambu Studio | Blender |
|---|---|---|---|---|
| Windows 11 | pass | tested | tested | tested |
| Linux (Ubuntu 22.04) | pass | tested | not yet run | tested |
| macOS | pass in CI | not yet run | not yet run | not yet run |

The script tests run on all three systems on every push (`.github/workflows/tests.yml`).

## Updating from the first version

The earlier version shipped a second skill, `print-critique`, and bash launchers. The critique is
now part of `3d-printing` (`references/critique.md`), so delete the old `print-critique` folder
from your skills folder, and run scripts with `python scripts/run.py` instead of
`bash scripts/run.sh`.

## Licence

MIT. See [LICENSE](LICENSE); a copy travels inside the `3d-printing` folder.
