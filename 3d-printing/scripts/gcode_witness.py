"""Colour-depth witnesses and prime-tower placement, read from a sliced project's actual G-code.

    python scripts/run.py gcode_witness.py sliced.3mf witnesses.json --out validation/gcode_witness.json

witnesses.json, in bed mm (the slicer's coordinates):
    [{"label": "moon", "bed_xy": [152.8, 87.3], "only": "#F3E7B0", "top_mm": 4.0}, ...]
Each witness passes when every extrusion within --radius of that point, from the first layer
to at least top_mm, is the one filament `only` (a slot colour from the project): a light colour
with no dark filament buried under it. "first_mm" (default the first layer) relaxes the start
for a colour that sits on a backing on purpose.

Prime tower (more than one filament printed): the project requests it, the G-code has tower
blocks, the tower lies inside --tower-area (the project's printable area by default) and clears the
part by --tower-gap mm. Exit 1 on any failure. Arcs (G2/G3) are sampled every 0.05 mm.
Only the first plate's G-code is read: keep the witnessed piece on plate 1.
"""
import argparse
import json
import re
import sys
import zipfile
from pathlib import Path

import numpy as np

NUMBER = r'-?(?:\d+(?:\.\d*)?|\.\d+)'


def read(file):
    with zipfile.ZipFile(file) as z:
        settings = json.loads(z.read('Metadata/project_settings.config'))
        names = sorted(n for n in z.namelist() if n.endswith('.gcode'))
        if not names:
            raise SystemExit(f'{file}: no G-code (re-saved without slicing?); slice it first')
        return settings, z.read(names[0]).decode(errors='replace')


def moves(gcode, colours):
    """Yield (layer_z, slot, feature, start_xy, end_xy, arc) for every extruding move."""
    xy = np.zeros(2); tool = None; layer = None; feature = ''; relative = True; epos = 0.
    for line in gcode.splitlines():
        if line.startswith('; Z_HEIGHT:'):
            layer = float(line.split(':')[1])
        elif line.startswith('; FEATURE:'):
            feature = line.split(':', 1)[1].strip()
        t = re.match(r'T(\d+)\b', line)
        if t and int(t[1]) < len(colours):
            tool = int(t[1]) + 1
        if line.startswith('M82'):
            relative = False
        elif line.startswith('M83'):
            relative = True
        elif line.startswith('G92 E'):
            epos = float(line.split('E')[1].split()[0])
        m = re.match(r'G([0123])\s', line)
        if not m:
            continue
        args = {k: float(v) for k, v in re.findall(r'([XYEIJ])(' + NUMBER + ')', line.split(';')[0])}
        end = np.array([args.get('X', xy[0]), args.get('Y', xy[1])])
        de = args.get('E', 0) if relative else args.get('E', epos) - epos
        if 'E' in args and not relative:
            epos = args['E']
        if layer is not None and de > 0 and tool is not None and np.linalg.norm(end - xy) > 0:
            arc = None
            if m[1] in '23' and ('I' in args or 'J' in args):
                arc = (xy + np.array([args.get('I', 0), args.get('J', 0)]), m[1] == '3')
            yield layer, tool, feature, xy.copy(), end, arc
        xy = end


def points_of(start, end, arc):
    if arc is None:
        return None
    center, ccw = arc
    a0 = np.arctan2(*(start - center)[::-1]); a1 = np.arctan2(*(end - center)[::-1]); r = np.linalg.norm(start - center)
    sweep = (a1 - a0) % (2 * np.pi) if ccw else -((a0 - a1) % (2 * np.pi))
    angles = a0 + np.linspace(0, sweep, max(2, int(abs(sweep) * r / .05) + 1))
    return center + r * np.c_[np.cos(angles), np.sin(angles)]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('file', type=Path)
    ap.add_argument('witnesses', type=Path)
    ap.add_argument('--out', type=Path)
    ap.add_argument('--radius', type=float, default=.25, help='mm around each witness point')
    ap.add_argument('--first-radius', type=float, help='mm around the point on the first layer only (default --radius); narrow strokes print their first layer as wall lines about 0.3 mm off centre')
    ap.add_argument('--tower-area', type=float, nargs=4, metavar=('X0', 'X1', 'Y0', 'Y1'), help="default: the project's printable area")
    ap.add_argument('--tower-gap', type=float, default=5, help='mm the tower must clear the part by')
    a = ap.parse_args()
    settings, gcode = read(a.file)
    colours = [c.upper() for c in settings['filament_colour']]
    first_layer = float(settings.get('initial_layer_print_height', '0.2'))
    first_radius = a.first_radius if a.first_radius is not None else a.radius
    wit = json.loads(a.witnesses.read_text())
    if not wit:
        raise SystemExit(f'{a.witnesses}: no witness points to check')
    pts = np.array([w['bed_xy'] for w in wit], float)
    seen = [dict() for _ in wit]                     # layer -> {colour: count}
    tower_pts, part_pts, tools = [], [], set()
    for layer, tool, feature, start, end, arc in moves(gcode, colours):
        tools.add(tool)
        curve = points_of(start, end, arc)
        (tower_pts if feature == 'Prime tower' else part_pts if feature != 'Custom' else []).append(end)
        if feature in ('Prime tower', 'Custom'):
            continue
        if curve is not None:
            dist = np.min(np.linalg.norm(pts[:, None] - curve, axis=2), axis=1)
        else:
            v = end - start; u = np.clip(((pts - start) @ v) / (v @ v), 0, 1)
            dist = np.linalg.norm(pts - (start + u[:, None] * v), axis=1)
        for i in np.flatnonzero(dist <= (first_radius if layer <= first_layer + 1e-6 else a.radius)):
            entry = seen[i].setdefault(layer, {}); c = colours[tool - 1]; entry[c] = entry.get(c, 0) + 1
    checks = []
    for w, s in zip(wit, seen):
        layers = sorted(s); only = w['only'].upper(); start = w.get('first_mm', first_layer)
        used = {c for z in layers if z >= start - 1e-6 for c in s[z]}
        ok = bool(layers) and used == {only} and min(z for z in layers if z >= start - 1e-6) <= start + 1e-6 \
            and layers[-1] >= w['top_mm'] - 1e-6
        checks.append({**w, 'filaments_seen': sorted(used), 'first_layer_mm': layers[0] if layers else None,
                       'top_layer_mm': layers[-1] if layers else None, 'pass': ok})
    report = {'file': str(a.file), 'sample_radius_mm': a.radius, 'first_layer_radius_mm': first_radius, 'witnesses': checks}
    if len(tools) > 1:
        tower = {'enable_prime_tower': settings.get('enable_prime_tower'), 'feature_blocks': gcode.count('; FEATURE: Prime tower')}
        if tower_pts and part_pts:
            t, p = np.array(tower_pts), np.array(part_pts)
            lo, hi, plo, phi = t.min(0), t.max(0), p.min(0), p.max(0)
            gap = max(lo[1] - phi[1], plo[1] - hi[1], lo[0] - phi[0], plo[0] - hi[0])
            bed = [[float(v) for v in corner.split('x')] for corner in settings['printable_area']]
            x0, x1, y0, y1 = a.tower_area or [min(x for x, _ in bed), max(x for x, _ in bed), min(y for _, y in bed), max(y for _, y in bed)]
            tower.update(bounds_xy_mm=[lo.tolist(), hi.tolist()], part_bounds_xy_mm=[plo.tolist(), phi.tolist()], clearance_mm=float(gap),
                         inside_area=bool(lo[0] >= x0 and hi[0] <= x1 and lo[1] >= y0 and hi[1] <= y1))
        tower['pass'] = bool(tower['enable_prime_tower'] == '1' and tower['feature_blocks'] > 0 and tower.get('inside_area')
                             and tower.get('clearance_mm', -1) > a.tower_gap)
        report['prime_tower'] = tower
    report['pass'] = all(c['pass'] for c in checks) and report.get('prime_tower', {'pass': True})['pass']
    if a.out:
        a.out.write_text(json.dumps(report, indent=1))
    for c in checks:
        print(f"{'PASS' if c['pass'] else 'FAIL'}  {c['label']}: {c['filaments_seen']} from {c['first_layer_mm']} to {c['top_layer_mm']} mm (want only {c['only']} to >= {c['top_mm']})")
    if 'prime_tower' in report:
        print(('PASS' if report['prime_tower']['pass'] else 'FAIL') + '  prime tower: ' + json.dumps(report['prime_tower']))
    sys.exit(0 if report['pass'] else 1)


if __name__ == '__main__':
    main()
