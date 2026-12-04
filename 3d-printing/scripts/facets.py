"""Find faceted curves in a printable mesh: long straight edges meeting at small angles.

A curve flattened into too few pieces (6 per Bezier, $fn=24, 48 segments for an 18 mm corner) prints and renders
as visible flats with kinks between them. This slices the mesh just under every flat top surface (each colour
layer's outline) and 0.1 mm above the bottom, walks every outline, and flags a "facet kink": a vertex under
--max-turn degrees where the flats either side stray at least --max-dev mm from the curve they stand in for
(about edge x turn / 4), and whose neighbour along the outline is a kink too. Turns at or above --max-turn are
deliberate corners (star points, cut edges); a lone kink is two shapes meeting at a shallow angle; faceting shows
up as runs. 0.02 mm is about what a 0.4 mm nozzle can show. Exit status 1 if any is found.

  facets.py part.3mf
  facets.py part.stl --z 2.0 4.4 --show 10
"""
import argparse
import sys
import warnings

import numpy as np
import trimesh

from surface_health import load_parts

warnings.filterwarnings("ignore", category=RuntimeWarning)


def load(path):
    """STL via trimesh; 3MF (OpenSCAD or Bambu project, sliced or not) with its component and build transforms
    applied, so parts that Bambu stores centred on themselves are sectioned where they print."""
    if not str(path).lower().endswith('.3mf'):
        return trimesh.load(path, force='mesh', process=True)
    meshes = [m for _, m in load_parts(path)]
    return trimesh.Trimesh(np.vstack([m.vertices for m in meshes]),
                           np.vstack([m.faces + n for m, n in zip(meshes, np.cumsum([0] + [len(m.vertices) for m in meshes[:-1]]))]),
                           process=True)


def section_heights(mesh):
    """0.1 mm above the bottom, and 0.05 mm under every flat, upward-facing surface (each colour layer's top).
    Bambu projects store the part centred on Z, so heights are found from the mesh, not assumed from 0."""
    bottom = mesh.bounds[0][2]
    up = mesh.face_normals[:, 2] > 0.999
    tops = set(np.round(mesh.triangles_center[up, 2], 3).tolist())
    return sorted({round(bottom + 0.1, 3)} | {round(z - 0.05, 3) for z in tops if z > bottom + 0.2})


def kinks(loop, max_turn, max_dev):
    p = np.asarray(loop)[:, :2]
    if len(p) > 2 and np.allclose(p[0], p[-1]):
        p = p[:-1]
    if len(p) < 4:
        return []
    d = np.roll(p, -1, 0) - p
    p = p[np.hypot(d[:, 0], d[:, 1]) > 1e-6]            # drop zero-length edges from the section
    # The mesh splits long edges into several triangles, which puts in-line points on the outline; merge them so
    # each flat is one edge and neighbouring kinks are neighbours. In line means within float32 noise (2e-5 mm) of
    # the chord through its neighbours. A turn-angle test is wrong here: on a curve finely cut into 0.12 mm pieces
    # every point turns under a fraction of a degree, so it merged whole gentle arcs into long chords and then
    # reported its own chords as facets.
    for _ in range(500):                                   # until nothing is in line (a split flat halves each pass)
        prv, nxt = np.roll(p, 1, 0), np.roll(p, -1, 0)
        c = nxt - prv
        off = np.abs(c[:, 0] * (p - prv)[:, 1] - c[:, 1] * (p - prv)[:, 0]) / np.maximum(np.hypot(c[:, 0], c[:, 1]), 1e-12)
        drop = off < 2e-5
        drop &= ~np.roll(drop, 1)                         # never two neighbours at once: each pass re-tests against the
                                                          # longer chord, whose offset on a real curve soon exceeds 2e-5
        if len(p) < 4 or not drop.any():
            break
        p = p[~drop]
    if len(p) < 4:
        return []
    d = np.roll(p, -1, 0) - p
    length = np.hypot(d[:, 0], d[:, 1])
    angle = np.arctan2(d[:, 1], d[:, 0])
    turn = np.degrees(np.abs((angle - np.roll(angle, 1) + np.pi) % (2 * np.pi) - np.pi))   # at vertex i
    shortest = np.minimum(length, np.roll(length, 1))
    dev = shortest * np.radians(turn) / 4               # how far a flat strays from the arc it replaces
    hit = (turn < max_turn) & (dev >= max_dev)
    hit &= np.roll(hit, 1) | np.roll(hit, -1)             # part of a run, not a lone junction
    return [(float(p[i, 0]), float(p[i, 1]), float(turn[i]), float(shortest[i]), float(dev[i])) for i in np.nonzero(hit)[0]]


ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('model')
ap.add_argument('--z', type=float, nargs='*', help='section heights in the file\'s own Z (default: near the bottom and just under every flat top)')
ap.add_argument('--max-turn', type=float, default=35.0, help='turns at or above this are deliberate corners (default 35)')
ap.add_argument('--max-dev', type=float, default=0.02, help='largest allowed stray of a flat from its curve, mm (default 0.02)')
ap.add_argument('--show', type=int, default=5, help='list this many worst kinks per height (default 5)')
a = ap.parse_args()

mesh = load(a.model)
heights = a.z or section_heights(mesh)
total = 0
print(a.model)
for z in heights:
    sec = mesh.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    if sec is None:
        continue
    found, loops = [], 0
    for loop in sec.discrete:
        loops += 1
        found += kinks(loop, a.max_turn, a.max_dev)
    total += len(found)
    print(f'  z {z:6.2f}: {loops:4d} outlines, {len(found):4d} facet kinks')
    for x, y, t, e, dv in sorted(found, key=lambda k: -k[4])[:a.show]:
        print(f'      at ({x:7.2f}, {y:7.2f}): turns {t:4.1f} deg between edges >= {e:.2f} mm, strays {dv:.3f} mm')
print('OK' if total == 0 else f'FAIL: {total} facet kinks; flatten curves by length or tolerance, not a fixed count')
sys.exit(0 if total == 0 else 1)
