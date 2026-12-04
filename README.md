# 3D printing skills for Claude Code

Two Claude Code skills for designing 3D prints as code on Windows with a Bambu Lab printer.

- **3d-printing** designs printable parts (boxes and lids, multi-colour relief art, Blender and
  OpenSCAD models) and checks each change on the actual print file before you print it.
- **print-critique** reviews a design drawn from a reference image before you see a render.

## Get started

1. Copy the skills into your Claude Code skills folder. In Git Bash:

   ```bash
   git clone https://github.com/Chris112/3d-printing-skills
   mkdir -p ~/.claude/skills
   cp -r 3d-printing-skills/3d-printing 3d-printing-skills/print-critique ~/.claude/skills/
   ```

2. Start Claude Code and ask: **"Set up the 3d-printing skill."**

   Claude follows [`3d-printing/references/setup.md`](3d-printing/references/setup.md): it checks
   for Python, Bambu Studio, Blender and the other tools, installs what is missing with your
   say-so, and records your printer and folders.

3. Ask for a print, for example: "Design a box with a drop-in lid, 80 × 60 × 40 mm inside."

## What you need

- Windows 10 or 11 with Claude Code and Git for Windows.
- Bambu Studio and a Bambu Lab printer. The skills were written on an H2C; setup lists what to
  adjust for another model.

Python 3.12, Blender and OpenSCAD are installed during setup when the route you use needs them.
