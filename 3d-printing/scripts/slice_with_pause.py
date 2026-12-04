"""Slice a single-colour part for a Bambu printer with pauses built in, and prove it.

  slice_with_pause.py part.stl out_sliced.3mf --printer X1C --z 71.6 [--z 21.6] [--material PLA]

Slices the STL with Bambu Studio's own profiles (bambu-studio-ai slice.py), drops
that G-code, adds the pauses, re-slices with the project's embedded settings and
checks every pause lands before the requested layer. Writes a print-ready sliced
3MF. (Multi-colour projects get pauses with `pauses.py add` and are sliced in Bambu
Studio by the user.)

The first slice runs the bambu-studio-ai skill's slice.py (found beside this skill, or in
BAMBU_STUDIO_AI); the re-slice calls Bambu Studio's command line (BAMBU_STUDIO_CLI overrides it). On
failure the work folder (slice-pause-*) is kept beside the output with the slicer's logs.
"""
from pathlib import Path
import argparse, json, os, subprocess, sys, tempfile, shutil, zipfile
sys.path.insert(0, str(Path(__file__).parent))
from pauses import pause_xml, gcode_pauses
import tools


ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('stl'); ap.add_argument('out')
ap.add_argument('--z', type=float, action='append', required=True)
ap.add_argument('--printer', required=True, help="the user's model, as bambu-studio-ai names it"); ap.add_argument('--material', default='PLA')
a = ap.parse_args()
out = Path(a.out)
BAMBU, BAMBU_AI = tools.bambu_studio(), tools.bambu_studio_ai()
if not BAMBU_AI:
    raise SystemExit('The bambu-studio-ai skill was not found. Install it (references/setup.md) or set BAMBU_STUDIO_AI.')
if not BAMBU:
    raise SystemExit('Bambu Studio was not found. Install it (references/setup.md) or set BAMBU_STUDIO_CLI.')
work = Path(tempfile.mkdtemp(prefix='slice-pause-', dir=out.parent))
ok = False
try:
    first = work / 'first.3mf'
    # slice.py finds Bambu Studio by itself, from BAMBU_STUDIO_CLI: give it the one found here, so both slices run the same program
    env = dict(os.environ, BAMBU_STUDIO_CLI=BAMBU[0]) if len(BAMBU) == 1 else None
    p = subprocess.run([sys.executable, str(BAMBU_AI / 'scripts/slice.py'), str(Path(a.stl).resolve()), '--printer', a.printer, '--material', a.material,
                        '-o', str(first), '--json'], env=env, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=900)
    (work / 'first_slice.log').write_text(p.stdout + p.stderr, encoding='utf-8')
    if p.returncode: raise SystemExit(p.stdout + p.stderr)
    project = work / 'with_pause.3mf'
    with zipfile.ZipFile(first) as src, zipfile.ZipFile(project, 'w', zipfile.ZIP_DEFLATED) as dst:
        for n in src.namelist():
            if '.gcode' not in n: dst.writestr(n, src.read(n))
        dst.writestr('Metadata/custom_gcode_per_layer.xml', pause_xml(a.z, 'Insert magnets, marked side up', False))
    p = subprocess.run([*BAMBU, '--slice', '0', '--outputdir', str(work.resolve()), '--export-3mf', 'final.3mf', str(project.resolve())],
                       cwd=work, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=900)
    (work / 'reslice.log').write_text(p.stdout + p.stderr, encoding='utf-8')
    if not (work / 'result.json').exists():
        raise SystemExit(f'slicer exit {p.returncode} without result.json: {p.stderr[-2000:]}')
    result = json.loads((work / 'result.json').read_text())
    if p.returncode: raise SystemExit(f'slice failed: {result["error_string"]}')
    plate = result['sliced_plates'][0]
    if plate['warning_message']: raise SystemExit(f'slicer warning: {plate["warning_message"]}')
    found = gcode_pauses(work / 'final.3mf')
    if [round(z, 2) for z in found] != sorted(round(z, 2) for z in a.z):
        raise SystemExit(f'pauses landed at {found}, wanted {sorted(a.z)}')
    shutil.copy(work / 'final.3mf', out)
    print(json.dumps({'output': str(out), 'printer': a.printer, 'pauses_before_layer_z': found,
                      'minutes': round(plate['total_predication'] / 60),
                      'grams': round(sum(f['total_used_g'] for f in plate['filaments']), 1)}))
    ok = True
finally:
    if ok:
        shutil.rmtree(work, ignore_errors=True)
    else:
        print(f'work files kept for diagnosis: {work}', file=sys.stderr)
