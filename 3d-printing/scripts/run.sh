#!/usr/bin/env bash
# Run a skill or project script in the skill's Python environment (references/setup.md).
# The skill's scripts/ folder is put on the import path, so a design's build.py can
# `from filament_project import ...` wherever the skill is installed.
# Usage: bash run.sh <script.py> [args...]
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
if [[ $# -lt 1 ]]; then
  echo "Usage: $0 <script.py> [arguments...]" >&2
  exit 2
fi
script="$1"; shift
if [[ "$script" != */* ]]; then script="$here/$script"; fi
if [[ ! -f "$script" ]]; then
  echo "Script not found: $script" >&2
  exit 2
fi
python_exe="${THREED_PYTHON:-$HOME/.3d-printing/venv/Scripts/python.exe}"
if [[ ! -x "$python_exe" ]]; then
  echo "Python environment not found: $python_exe. Create it (references/setup.md) or set THREED_PYTHON." >&2
  exit 2
fi
export PYTHONUTF8=1
export PYTHONPATH="$here${PYTHONPATH:+:$PYTHONPATH}"
exec "$python_exe" "$script" "$@"
