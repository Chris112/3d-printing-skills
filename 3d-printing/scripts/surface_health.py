"""Check exported parts for collapsed triangles and sampled surface folds.

Usage: surface_health.py print.3mf --spacing 0.25 --json report.json
       surface_health.py part.stl --axes xyz

Ray crossings must alternate entering/leaving a solid, including sealed cavities.
This catches geometrically inverted surfaces that pass watertight topology checks.
It is a sampled check, not a proof of absence of all triangle intersections.
3MF components and build transforms are applied; each colour part is checked alone.
"""
import argparse
import json
from pathlib import Path, PurePosixPath
import xml.etree.ElementTree as ET
import zipfile

import numpy as np
import trimesh

CORE = '{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}'
PROD = '{http://schemas.microsoft.com/3dmanufacturing/production/2015/06}'


def transform(value):
    m = np.eye(4)
    if value:
        m[:, :3] = np.asarray(value.split(), float).reshape(4, 3)
    return m


def load_parts(path):
    """Return named meshes, preserving exported indexing and actual instances."""
    if Path(path).suffix.lower() != '.3mf':
        scene = trimesh.load(path, force='scene', process=False)
        mesh = scene.to_geometry()
        mesh.merge_vertices(digits_vertex=12)
        return [('mesh', mesh)]
    with zipfile.ZipFile(path) as z:
        names = {}
        if 'Metadata/model_settings.config' in z.namelist():
            cfg = ET.fromstring(z.read('Metadata/model_settings.config'))
            for p in cfg.findall('.//part'):
                meta = p.find("metadata[@key='name']")
                if meta is not None:
                    names[p.get('id')] = meta.get('value')
        files = {}
        def objects(filename):
            if filename not in files:
                root = ET.fromstring(z.read(filename))
                files[filename] = (root, {o.get('id'): o for o in root.findall(f'{CORE}resources/{CORE}object')})
            return files[filename]
        out = []
        def visit(filename, oid, matrix, ancestors):
            key = (filename, oid)
            if key in ancestors:
                raise ValueError('cyclic 3MF components')
            obj = objects(filename)[1][oid]
            mesh = obj.find(f'{CORE}mesh')
            if mesh is not None:
                v = np.array([[float(e.get(k)) for k in 'xyz'] for e in mesh.findall(f'{CORE}vertices/{CORE}vertex')])
                f = np.array([[int(e.get(k)) for k in ('v1', 'v2', 'v3')] for e in mesh.findall(f'{CORE}triangles/{CORE}triangle')])
                v = np.c_[v, np.ones(len(v))] @ matrix
                out.append((names.get(oid, obj.get('name', f'{filename}:{oid}')), trimesh.Trimesh(v[:, :3], f, process=False)))
            for c in obj.findall(f'{CORE}components/{CORE}component'):
                dest = c.get(f'{PROD}path')
                target = str(PurePosixPath(filename).parent / dest) if dest and not dest.startswith('/') else (dest or filename)
                visit(target.lstrip('/'), c.get('objectid'), transform(c.get('transform')) @ matrix, ancestors | {key})
        root = objects('3D/3dmodel.model')[0]
        if root.get('unit', 'millimeter') != 'millimeter':
            raise ValueError('surface_health expects millimetre 3MF coordinates; convert other units first')
        for item in root.findall(f'{CORE}build/{CORE}item'):
            visit('3D/3dmodel.model', item.get('objectid'), transform(item.get('transform')), set())
        if not out:
            raise ValueError('3MF has no built mesh instances')
        return out


def inverted_caps(mesh, bottom=0.0, tolerance=1e-9):
    """For a vertical unit extrusion only: every cap above the bottom faces up."""
    t = mesh.triangles
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    bad = (t[:, :, 2].min(axis=1) > bottom + tolerance) & (n[:, 2] < -tolerance)
    return int(bad.sum())


def flip_collinear_faces(mesh, passes=200):
    """Zero-area faces whose three corners lie on a line (a 'cap': every edge long, so no short edge to collapse) are
    removed by flipping their long edge into the neighbour across it: (b, u, w) with b on u-w, and (w, u, d) become
    (b, u, d) and (b, d, w). Same surface, same watertight topology. Booleans leave whole fans of these along straight
    edges (Christmas house, Nov 2026: 1007), so a cap is flipped only into a neighbour with area: each flip removes one,
    and a fan unwinds from its end. Returns the mesh; leaves any face it can't flip for the caller."""
    V = mesh.vertices; F = mesh.faces.copy()
    for _ in range(passes):
        t = V[F]; area = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1)
        bad = np.flatnonzero(area == 0)
        if not len(bad):
            break
        near = np.flatnonzero(np.isin(F, np.unique(F[bad])).any(axis=1))   # every face round a bad face's corners
        edge = {}
        for i in near:
            a, b, c = F[i]; edge[(a, b)] = i; edge[(b, c)] = i; edge[(c, a)] = i
        changed = False
        for f in bad:
            tri = F[f]
            if area[f] != 0 or len(set(tri)) < 3:
                continue
            L = [np.linalg.norm(V[tri[(i + 1) % 3]] - V[tri[(i + 2) % 3]]) for i in range(3)]
            k = int(np.argmax(L)); b, u, w = tri[k], tri[(k + 1) % 3], tri[(k + 2) % 3]
            g = edge.get((w, u))
            if g is None or area[g] == 0:
                continue
            d = [x for x in F[g] if x not in (u, w)]
            if len(d) != 1 or d[0] == b or (b, d[0]) in edge or (d[0], b) in edge:
                continue
            d = d[0]
            F[f] = (b, u, d); F[g] = (b, d, w); changed = True
            for e in ((b, u), (u, w), (w, b), (w, u), (u, d), (d, w)):
                edge.pop(e, None)
            for i in (f, g):
                x, y, z = F[i]; edge[(x, y)] = i; edge[(y, z)] = i; edge[(z, x)] = i
                q = V[F[i]]; area[i] = np.linalg.norm(np.cross(q[1] - q[0], q[2] - q[0]))
        if not changed:
            break
    out = trimesh.Trimesh(V.copy(), F, process=False)
    return out if out.is_watertight and out.is_winding_consistent else mesh


def collapse_degenerate_edges(mesh, max_move=1e-5):
    """Explicit repair of zero-area faces: collinear caps are edge-flipped (flip_collinear_faces), then the rest go
    by short, topology-preserving edge collapse.

    Never called by the checker. Raises rather than filling holes or joining
    unrelated nearby surfaces. Intended for numerical remnants after booleans.
    """
    mesh = flip_collinear_faces(mesh.copy())
    original = mesh.vertices.copy()
    for _ in range(100):
        bad = np.flatnonzero(mesh.area_faces == 0)
        if not len(bad):
            mesh.remove_unreferenced_vertices()
            return mesh
        repaired = False
        for face in mesh.faces[bad]:
            edges = [(int(face[i]), int(face[(i+1) % 3])) for i in range(3)]
            for a, b in sorted(edges, key=lambda e: np.linalg.norm(mesh.vertices[e[0]]-mesh.vertices[e[1]])):
                if np.linalg.norm(original[a]-original[b]) > max_move:
                    continue
                faces = mesh.faces.copy(); faces[faces == b] = a
                keep = (faces[:, 0] != faces[:, 1]) & (faces[:, 1] != faces[:, 2]) & (faces[:, 0] != faces[:, 2])
                candidate = trimesh.Trimesh(mesh.vertices.copy(), faces[keep], process=False)
                if candidate.is_watertight and candidate.is_winding_consistent and len(candidate.faces) < len(mesh.faces):
                    mesh = candidate; repaired = True
                    break
            if repaired:
                break
        if not repaired:
            raise ValueError('collapsed face cannot be repaired by a bounded manifold edge collapse')
    raise ValueError('degenerate-edge repair exceeded 100 iterations')


def ray_winding(mesh, spacing=0.25, axis=2, tolerance=1e-5):
    """Rasterize triangle intersections and validate signed occupancy along rays."""
    other = [i for i in range(3) if i != axis]
    order = other + [axis]
    t = mesh.triangles[:, :, order]
    lo, hi = t[:, :, :2].min((0, 1)), t[:, :, :2].max((0, 1))
    start = lo + spacing * np.array([0.371, 0.613])
    dims = np.maximum(1, np.ceil((hi - start) / spacing).astype(int))
    if int(np.prod(dims)) > 10_000_000:
        raise ValueError('ray grid exceeds 10 million samples; choose a coarser spacing')
    records = []
    for a, b, c in t:
        den = (b[1]-c[1])*(a[0]-c[0]) + (c[0]-b[0])*(a[1]-c[1])
        if abs(den) <= 1e-15:
            continue
        bounds = np.array([np.minimum(np.minimum(a[:2], b[:2]), c[:2]), np.maximum(np.maximum(a[:2], b[:2]), c[:2])])
        first = np.maximum(0, np.ceil((bounds[0]-start)/spacing).astype(int))
        last = np.minimum(dims-1, np.floor((bounds[1]-start)/spacing).astype(int))
        if (last < first).any():
            continue
        jj, ii = np.meshgrid(np.arange(first[0], last[0]+1), np.arange(first[1], last[1]+1))
        xx, yy = start[0]+jj*spacing, start[1]+ii*spacing
        u = ((b[1]-c[1])*(xx-c[0]) + (c[0]-b[0])*(yy-c[1]))/den
        v = ((c[1]-a[1])*(xx-c[0]) + (a[0]-c[0])*(yy-c[1]))/den
        # Skip exact edges to avoid counting both triangles along a shared edge.
        mask = (u > 1e-10) & (v > 1e-10) & (u+v < 1-1e-10)
        if mask.any():
            ray = ii[mask]*dims[0]+jj[mask]
            height = u[mask]*a[2]+v[mask]*b[2]+(1-u[mask]-v[mask])*c[2]
            # The sign follows the original outward normal, not local XY winding.
            orientation = -1 if axis == 1 else 1
            records.append((ray, height, np.full(len(ray), 1 if den*orientation > 0 else -1)))
    if not records:
        return {'rays_with_hits': 0, 'invalid_rays': 0, 'examples_mm': []}
    ray, height, sign = [np.concatenate([r[i] for r in records]) for i in range(3)]
    idx = np.lexsort((-height, ray)); ray, height, sign = ray[idx], height[idx], sign[idx]
    # Coincident opposite surfaces cancel within the explicit numerical tolerance.
    new = np.r_[True, (ray[1:] != ray[:-1]) | (np.abs(np.diff(height)) > tolerance)]
    starts = np.flatnonzero(new)
    ray, height, sign = ray[starts], height[starts], np.add.reduceat(sign, starts)
    new_ray = np.r_[True, ray[1:] != ray[:-1]]
    ray_starts = np.flatnonzero(new_ray)
    acc = np.cumsum(sign)
    baseline = np.repeat(np.r_[0, acc[ray_starts[1:]-1]], np.diff(np.r_[ray_starts, len(ray)]))
    occupancy = acc - baseline
    # A proper solid has occupancy 0 or 1; it ends at 0 on every ray.
    ends = np.r_[ray_starts[1:]-1, len(ray)-1]
    bad = (occupancy < 0) | (occupancy > 1)
    bad[ends] |= occupancy[ends] != 0
    bad_ids = np.unique(ray[bad])
    examples = []
    for r in bad_ids[:5]:
        k = np.flatnonzero(bad & (ray == r))[0]
        point = np.zeros(3)
        point[other] = start + spacing*np.array([r % dims[0], r // dims[0]])
        point[axis] = height[k]
        examples.append(np.round(point, 6).tolist())
    return {'rays_with_hits': len(ray_starts), 'invalid_rays': len(bad_ids), 'examples_mm': examples}


def inspect(mesh, spacing=0.25, axes='z'):
    area = mesh.area_faces
    result = {'triangles': len(mesh.faces), 'watertight': bool(mesh.is_watertight),
              'consistent_winding': bool(mesh.is_winding_consistent),
              'collapsed_triangles': int((area == 0).sum()),
              'near_zero_triangles': int((area <= 1e-9).sum()),
              'axes': {axis: ray_winding(mesh, spacing, 'xyz'.index(axis)) for axis in axes}}
    result['pass'] = result['watertight'] and result['consistent_winding'] and not result['collapsed_triangles'] and all(not r['invalid_rays'] for r in result['axes'].values())
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('model')
    ap.add_argument('--spacing', type=float, default=0.25)
    ap.add_argument('--axes', default='z', choices=['z', 'xyz'])
    ap.add_argument('--json', type=Path)
    args = ap.parse_args()
    if args.spacing <= 0:
        ap.error('--spacing must be positive')
    reports = []
    for name, mesh in load_parts(args.model):
        report = inspect(mesh, args.spacing, args.axes)
        reports.append({'name': name, **report})
        print(name, json.dumps(report), flush=True)
    report = {'model': str(args.model), 'spacing_mm': args.spacing, 'sampled_only': True,
              'parts': reports, 'pass': bool(reports) and all(r['pass'] for r in reports)}
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, indent=2))
    print('PASS' if report['pass'] else 'FAIL: exported surface health')
    return 0 if report['pass'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
