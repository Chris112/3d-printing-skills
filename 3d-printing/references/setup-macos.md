# Installing the tools on macOS

Part of [setup.md](setup.md). **Not yet run on a Mac:** the script tests pass on macOS, but the
slicing and Blender steps have only been run on Windows and Linux. The paths below are the ones
the official apps install to. If a step fails, say so to the user and record what fixed it.

Package names checked against Homebrew on 4 December 2026:

```
brew install python@3.12
brew install --cask bambu-studio
brew install --cask blender
```

Without Homebrew, install Python from python.org and the two apps from their own download pages.
Start the environment setup with `python3.12 scripts/run.py --setup-python`.

- **The usual places** the scripts look: `/Applications/BambuStudio.app/Contents/MacOS/BambuStudio`
  and `/Applications/Blender.app/Contents/MacOS/Blender` (also under `~/Applications`), and
  `~/.3d-printing/venv/bin/python`.
- **First launch.** macOS asks the user to confirm an app downloaded from the internet. Have them
  open Bambu Studio and Blender once from Finder before the scripts call them.
