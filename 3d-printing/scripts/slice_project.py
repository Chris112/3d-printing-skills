"""Slice a Bambu project with Bambu Studio, keeping its embedded printer, filament and process
settings and its layer pauses (no presets are reloaded, so the prime-tower setting survives).

    python scripts/run.py slice_project.py project_unsliced.3mf out_sliced.3mf [--workdir DIR]

Calls Bambu Studio's command line (found by tools.py; BAMBU_STUDIO_CLI overrides it). Keep the files on a local drive:
network paths make the slicer slow and fragile. The slicer's stdout, result.json and the raw
output stay in --workdir (default: <out folder>/validation/slice) whether it succeeds or fails.
Fails when the slicer fails, writes no project or no G-code, or any plate prints more than one
filament without prime-tower toolpaths. An earlier attempt's output in --workdir is removed first.
"""
from pathlib import Path
import argparse
import json
import re
import subprocess
import sys
import zipfile
sys.path.insert(0, str(Path(__file__).parent))
import tools


ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('source', type=Path)
ap.add_argument('out', type=Path)
ap.add_argument('--workdir', type=Path)
ap.add_argument('--timeout', type=int, default=1800, help='seconds')
a = ap.parse_args()
work = a.workdir or a.out.parent / 'validation' / 'slice'
work.mkdir(parents=True, exist_ok=True)
product = work / a.out.name
for earlier in (product, work / 'result.json'):   # what an earlier attempt left must never be read as this one's
    earlier.unlink(missing_ok=True)
cli = tools.bambu_studio()
if not cli:
    sys.exit('Bambu Studio was not found. Install it (references/setup.md) or set BAMBU_STUDIO_CLI.')
run = subprocess.run([*cli, '--slice', '0', '--debug', '2', '--outputdir', str(work.resolve()), '--export-3mf', a.out.name, str(a.source.resolve())],
                     cwd=work, capture_output=True, encoding='utf-8', errors='replace', timeout=a.timeout)
(work / 'stdout.log').write_text(run.stdout + '\n' + run.stderr, encoding='utf-8')
result = json.loads((work / 'result.json').read_text()) if (work / 'result.json').exists() else {}
(work / 'slice_result.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
print('exit', run.returncode, flush=True)
if run.returncode:
    print(run.stdout[-5000:] + run.stderr[-3000:])
    sys.exit(f'slice failed (exit {run.returncode}); logs kept in {work}')
if not product.exists():
    sys.exit(f'no output project; result.json: {result}; logs kept in {work}')
with zipfile.ZipFile(product) as z:
    plates = {n: z.read(n).decode(errors='replace') for n in sorted(z.namelist()) if n.endswith('.gcode')}
    if not plates:
        sys.exit(f'output has no G-code; logs kept in {work}')
    settings = json.loads(z.read('Metadata/project_settings.config'))
for name, gcode in plates.items():   # one G-code file per plate
    # filament changes are T<slot index>; Bambu's housekeeping codes (T1000, T65535, ...) are larger
    used = sorted({int(t) for t in re.findall(r'^T(\d+)\b', gcode, re.M) if int(t) < len(settings.get('filament_colour', []))})
    tower_blocks = gcode.count('; FEATURE: Prime tower')
    tower = {'gcode': name, 'filaments_printed': len(used), 'enable_prime_tower': settings.get('enable_prime_tower'), 'tower_feature_blocks': tower_blocks}
    print(json.dumps(tower))
    if len(used) > 1 and (settings.get('enable_prime_tower') != '1' or tower_blocks == 0):
        sys.exit(f'{name}: {len(used)} filaments print without a prime tower ({tower}); set it in the project '
                 f'(filament_project.write_project tower_xy=...). Output kept in {work}')
product.replace(a.out)
print(json.dumps(result, indent=2), flush=True)
