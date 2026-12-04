"""Report on a printable mesh and optionally fail on the checks that matter.

Reads STL, OpenSCAD 3MF (per-triangle colours) or Bambu project 3MF. Prints size,
volume, solid bodies, sealed voids (inward shells, e.g. magnet pockets), zero-volume
slivers and colours. Exit status 1 if any requested check fails.

  check_mesh.py part.stl
  check_mesh.py lid.3mf --voids 4 --colours 4
  check_mesh.py new_lid.stl --reference old_lid.stl --tolerance 0.5
  check_mesh.py base.stl --lid lid.stl --seat 72        # lid must not intersect base;
                                                        # void XY centres must match
"""
import argparse, sys, zipfile, re
import xml.etree.ElementTree as ET
import warnings
import numpy as np, trimesh, manifold3d as md
warnings.filterwarnings("ignore", category=RuntimeWarning)   # zero-volume slivers divide by zero in trimesh

def load(path):
    """Return (trimesh, per-triangle colour ids or None).

    STL stores every triangle separately, so exact duplicate vertices are merged.
    3MF is already indexed and is kept as written: merging near-duplicates there
    can join separate colour regions and fake defects.
    """
    if not str(path).lower().endswith('.3mf'):
        return trimesh.load(path, force='mesh', process=True), None
    verts, faces, colours = [], [], []
    with zipfile.ZipFile(path) as z:
        for name in z.namelist():
            if not name.endswith('.model'): continue
            root = ET.fromstring(z.read(name))
            for mesh in root.iter():
                if not mesh.tag.endswith('}mesh'): continue
                base = sum(len(v) for v in verts)
                v = [[float(e.get(a)) for a in 'xyz'] for e in mesh.iter() if e.tag.endswith('}vertex')]
                tris = [t for t in mesh.iter() if t.tag.endswith('}triangle')]
                verts.append(v)
                faces.extend([[int(t.get(k)) + base for k in ('v1', 'v2', 'v3')] for t in tris])
                # OpenSCAD writes p1 (basematerial index); Bambu writes paint_color.
                colours.extend([t.get('p1') or t.get('paint_color') or '' for t in tris])
    # Geometry comes from surface_health.load_parts, which applies 3MF component and build
    # transforms (Bambu stores each part centred on itself); colours only need the set used.
    from surface_health import load_parts
    return trimesh.util.concatenate([m for _, m in load_parts(path)]), colours

def shells(mesh):
    """Volumes of connected components (positive = solid, negative = sealed void)."""
    comps = trimesh.graph.connected_components(mesh.face_adjacency, nodes=np.arange(len(mesh.faces)))
    return [(mesh.submesh([c], append=True)) for c in comps]

def manifold(mesh):
    s = md.Manifold(md.Mesh(np.asarray(mesh.vertices, np.float32), np.asarray(mesh.faces, np.uint32)))
    if s.status() != md.Error.NoError: raise SystemExit(f'not a valid manifold: {s.status()}')
    return s

def void_centres(mesh):
    return sorted((round(float(s.centroid[0]), 2), round(float(s.centroid[1]), 2))
                  for s in shells(mesh) if s.volume < -1e-3)

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('model')
ap.add_argument('--voids', type=int, help='expected number of sealed voids')
ap.add_argument('--colours', type=int, help='expected number of colours (3MF)')
ap.add_argument('--reference', help='mesh to compare volume against')
ap.add_argument('--tolerance', type=float, default=1.0, help='allowed volume difference, %% (default 1)')
ap.add_argument('--lid', help='lid mesh to seat on this base')
ap.add_argument('--seat', type=float, help='Z of the lid underside when seated')
a = ap.parse_args()

mesh, colours = load(a.model)
failures = []
parts = shells(mesh)
solids = [p.volume for p in parts if p.volume > 1e-3]
voids = [p.volume for p in parts if p.volume < -1e-3]
slivers = [p.volume for p in parts if abs(p.volume) <= 1e-3]
print(f'{a.model}')
print(f'  size {np.round(mesh.extents, 2).tolist()} mm, volume {mesh.volume:.1f} mm3, {len(mesh.faces)} triangles')
print(f'  watertight {mesh.is_watertight}, consistent winding {mesh.is_winding_consistent}')
print(f'  solid bodies {len(solids)}, sealed voids {len(voids)} {[round(float(-v), 1) for v in voids]}, zero-volume slivers {len(slivers)}')
if not (mesh.is_watertight and mesh.is_winding_consistent): failures.append('not watertight / inconsistent winding')
if len(solids) != 1: failures.append(f'{len(solids)} solid bodies (expected 1)')
if a.voids is not None and len(voids) != a.voids: failures.append(f'{len(voids)} voids (expected {a.voids})')
if colours is not None:
    used = sorted(set(colours)); print(f'  colours used {len(used)}: {used}')
    if a.colours is not None and len(used) != a.colours: failures.append(f'{len(used)} colours (expected {a.colours})')
if a.reference:
    ref, _ = load(a.reference)
    diff = 100 * (mesh.volume - ref.volume) / ref.volume
    print(f'  volume vs reference {ref.volume:.1f} mm3: {diff:+.3f} %')
    if abs(diff) > a.tolerance: failures.append(f'volume differs from reference by {diff:+.2f} %')
if a.lid:
    if a.seat is None: raise SystemExit('--lid needs --seat')
    lid, _ = load(a.lid)
    seated = lid.copy(); seated.apply_translation([0, 0, a.seat])
    overlap = (manifold(mesh) ^ manifold(seated)).volume()
    print(f'  lid overlap when seated at Z{a.seat}: {overlap:.4f} mm3')
    if abs(overlap) > 1e-3: failures.append(f'lid intersects base ({overlap:.3f} mm3)')
    b, l = void_centres(mesh), void_centres(lid)
    print(f'  void centres base {b}\n               lid  {l}')
    if b != l: failures.append('base and lid voids (magnets) are not aligned')
for f in failures: print('FAIL:', f)
print('OK' if not failures else f'{len(failures)} check(s) failed')
sys.exit(1 if failures else 0)
