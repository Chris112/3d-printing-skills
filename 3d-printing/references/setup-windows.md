# Installing the tools on Windows

Part of [setup.md](setup.md). Tested on Windows 11.

Package names checked against winget on 4 December 2026. Each installer raises a Windows prompt
the user has to accept:

```
winget install -e --id Python.Python.3.12
winget install -e --id Bambulab.Bambustudio
winget install -e --id BlenderFoundation.Blender
winget install -e --id Git.Git
```

Git is only needed to fetch the bambu-studio-ai skill.

- **A new program is on `PATH` only in a new shell.** After an install, ask the user to restart
  the agent, or call the program by its full path.
- **`py -3 --version` must print a version.** "Unable to create process" means the launcher points
  at a Python that was removed: install 3.12 and start `run.py` with
  `py -3.12 scripts\run.py --setup-python`.
- **Bambu Studio "Bad Image" for `libmpfr-4.dll`:** version 2.9.2 build 62 can fail to start when
  Windows 11 Smart App Control is on. The 2.9.2 release page on GitHub carries a fixed installer
  (build 63).
- **Shells.** The commands in this skill are the same in PowerShell, cmd and Git Bash. In Git
  Bash an argument that starts with `/` is rewritten into a Windows path, so write a Windows
  switch as `//FI`. From PowerShell, `bash` may be the WSL launcher, not Git Bash; nothing in this
  skill needs bash.
- **The usual places** the scripts look: `C:\Program Files\Bambu Studio\bambu-studio.exe`, the newest
  `C:\Program Files\Blender Foundation\Blender *\blender.exe`, and
  `%USERPROFILE%\.3d-printing\venv\Scripts\python.exe`.
