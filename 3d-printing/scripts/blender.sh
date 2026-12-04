#!/usr/bin/env bash
# Run a skill or project script in headless Blender.
# Usage: bash blender.sh <script.py> [args...]     (args go after Blender's "--")
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
if [[ $# -lt 1 ]]; then
  echo "Usage: $0 <script.py> [arguments...]" >&2
  exit 2
fi
script="$1"; shift
if [[ "$script" != */* ]]; then
  script="$here/$script"
fi
if [[ ! -f "$script" ]]; then
  echo "Blender script not found: $script" >&2
  exit 2
fi
blender_exe="${THREED_BLENDER:-$(command -v blender || true)}"
if [[ -z "$blender_exe" ]]; then   # the newest install under Program Files
  for candidate in "/c/Program Files/Blender Foundation"/Blender*/blender.exe; do
    if [[ -x "$candidate" ]]; then blender_exe="$candidate"; fi
  done
fi
if [[ -z "$blender_exe" ]]; then
  echo "Blender not found. Install it (references/setup.md) or set THREED_BLENDER to blender.exe." >&2
  exit 2
fi
exec "$blender_exe" --background --factory-startup --python-exit-code 1 \
  --python "$script" -- "$@"
