"""Compare a working opening (a hook's throat, a clip's slot) between the reference product and the new model.

A styling change can shrink an opening the user relies on while every number in the notes still passes. Shower
Hooks v1 kept the original's 20 mm J gap and tip heights, but full-round U bends narrowed the bottom of each
throat to 9-17 mm and ended the tips 1.5 mm lower, and the hook grew from 15 to 25 mm wide: towels and
flannels "only just fit" (printed 16 Oct 2026). A hanging loop goes round the hook's width, so the depth along
--axis is a working dimension too.

This sections each model across --axis (default z: a profile extruded along z, or a hook printed on its side),
crops the section to the window box round the opening (x0,y0,x1,y1 in the section's own coordinates, as
--show prints them; write --window=-5,... when a number is negative), turns it so the opening faces up
(--up), and measures the clear width every 0.25 mm from the opening's floor (the lowest solid in the box) up to where it stops having two walls. Exit 1 if the model's
opening is narrower than the reference's by more than --tol at any height above the floor, its walls end
more than --tol lower, or its depth along --axis differs by more than --tol (pass --allow-depth only when the
user agreed the new width).

  openings.py --ref original.3mf --ref-window=90,45,130,100 --model hooks_H2C.3mf --parts 'hook_A$' \\
      --window=20,30,80,75 --up=-x
  openings.py --show hooks_H2C.3mf --parts hook_A     # print the section's solid outline boxes
"""
import argparse
import json
import re
import sys

import manifold3d as m3
import numpy as np

from surface_health import load_parts

ROTATE = {'+y': 0, '-x': -90, '-y': 180, '+x': 90}   # degrees (counter-clockwise) that turn the opening to +y
CYCLE = {'x': [1, 2, 0], 'y': [2, 0, 1], 'z': [0, 1, 2]}   # even permutations: the chosen axis becomes z


def section(path, parts=None, axis='z', at=None):
    """The model's cross-section through `axis` (mid-depth unless `at`) as a CrossSection, and its depth."""
    meshes = [m for name, m in load_parts(path) if parts is None or re.search(parts, name)]
    if not meshes:
        raise SystemExit(f'{path}: no part matches {parts!r}')
    solid = m3.Manifold()
    for m in meshes:
        v = np.asarray(m.vertices, np.float64)[:, CYCLE[axis]]
        solid += m3.Manifold(m3.Mesh64(v, np.asarray(m.faces, np.uint64)))
    z0, z1 = solid.bounding_box()[2], solid.bounding_box()[5]
    return solid.slice((z0 + z1) / 2 if at is None else at), round(z1 - z0, 2)


def profile(cs, window, up='+y', step=0.25):
    """[(height above floor, clear width)] while the opening has two walls, and the height its walls end."""
    x0, y0, x1, y1 = window
    cs = (cs ^ m3.CrossSection.square((x1 - x0, y1 - y0)).translate((x0, y0))).rotate(ROTATE[up])
    if cs.is_empty():
        raise SystemExit(f'nothing solid inside the window {window}')
    bx0, floor, bx1, top = cs.bounds()
    rows, started = [], False
    for h in np.arange(step, top - floor, step):
        line = cs ^ m3.CrossSection.square((bx1 - bx0 + 2, 0.02)).translate((bx0 - 1, floor + h - 0.01))
        runs = sorted((p.bounds()[0], p.bounds()[2]) for p in line.decompose())
        if len(runs) >= 2:
            started = True
            rows.append((round(float(h), 2), round(max(b[0] - a[1] for a, b in zip(runs, runs[1:])), 2)))
        elif started:
            break
    return rows, (rows[-1][0] if rows else 0.0)


def compare(ref, model, tol=0.5, depths=None):
    """Failures: heights where the model is narrower than the reference by more than tol, a lower wall end, and
    (given depths=(ref, model)) a different depth."""
    (ref_rows, ref_top), (rows, top) = ref, model
    width = dict(rows)
    fails = [dict(height=h, ref=w, model=width.get(h, 0.0)) for h, w in ref_rows if width.get(h, 0.0) < w - tol]
    if top < ref_top - tol:
        fails.append(dict(walls_end=top, ref_walls_end=ref_top))
    if depths and abs(depths[1] - depths[0]) > tol:
        fails.append(dict(depth=depths[1], ref_depth=depths[0]))
    return fails


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--show', help='print the section outline boxes of this file and exit')
    ap.add_argument('--ref'), ap.add_argument('--ref-window'), ap.add_argument('--ref-parts')
    ap.add_argument('--ref-up', default='+y', choices=ROTATE)
    ap.add_argument('--model'), ap.add_argument('--window'), ap.add_argument('--parts')
    ap.add_argument('--up', default='+y', choices=ROTATE)
    ap.add_argument('--axis', default='z', choices=CYCLE)
    ap.add_argument('--tol', type=float, default=0.5)
    ap.add_argument('--allow-depth', action='store_true', help='the user agreed a different depth (width)')
    ap.add_argument('--json')
    a = ap.parse_args()
    if a.show:
        for p in section(a.show, a.parts, a.axis)[0].decompose():
            print('solid box', [round(v, 1) for v in p.bounds()])
        return
    box = lambda s: [float(v) for v in s.split(',')]
    (ref_cs, ref_depth), (cs, depth) = section(a.ref, a.ref_parts, a.axis), section(a.model, a.parts, a.axis)
    ref, model = profile(ref_cs, box(a.ref_window), a.ref_up), profile(cs, box(a.window), a.up)
    fails = compare(ref, model, a.tol, None if a.allow_depth else (ref_depth, depth))
    pick = lambda rows: [r for r in rows if r[0] in (0.5, 1, 2, 3, 5, 6, 8, 10, 12, 15, 20, 30)]
    print(f'reference: depth {ref_depth} mm; walls end {ref[1]} mm up; widths {pick(ref[0])}')
    print(f'model:     depth {depth} mm; walls end {model[1]} mm up; widths {pick(model[0])}')
    for f in fails[:8]:
        print('NARROWER', f)
    print(f'{"FAIL" if fails else "PASS"}: {len(fails)} differences from the reference beyond {a.tol} mm')
    if a.json:
        json.dump(dict(ref=ref, model=model, ref_depth=ref_depth, depth=depth, fails=fails, pass_=not fails),
                  open(a.json, 'w'), indent=1)
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
