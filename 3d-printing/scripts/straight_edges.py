"""Check declared straight runs in actual exported mesh sections.

straight_edges.py print.3mf --contracts edges.json --json validation/straight_edges.json

Contracts contain runs: name, part, start/end XY, heights_mm, search_mm and
tolerance_mm. Start/end exclude intended caps and joins. A 4x4 row-vector
coordinate_transform optionally converts assembled file coordinates to design mm.
The checker measures normal deviation from a fitted line, not triangle count.
It fails on missing coverage as well as excessive drift. No automatic repair.
"""
import argparse
import json
from pathlib import Path
import numpy as np
import manifold3d as md
from surface_health import load_parts


def measure_run(polygons, start, end, search_mm=2.0, spacing_mm=0.025, tolerance_mm=0.02):
    start, end = np.asarray(start, float), np.asarray(end, float)
    length = np.linalg.norm(end-start)
    if length <= 0 or spacing_mm <= 0 or search_mm <= 0 or tolerance_mm <= 0:
        raise ValueError('run length, spacing, search and tolerance must be positive')
    tangent = (end-start)/length
    normal = np.array([tangent[1], -tangent[0]])
    segments = []
    for polygon in polygons:
        local = (np.asarray(polygon)-start) @ np.c_[tangent, normal]
        for a, b in zip(local, np.roll(local, -1, axis=0)):
            if max(a[0], b[0]) >= 0 and min(a[0], b[0]) <= length and max(a[1], b[1]) >= -search_mm and min(a[1], b[1]) <= search_mm:
                segments.append((a, b))
    along = np.linspace(0, length, max(3, int(np.ceil(length/spacing_mm))+1))
    offsets = np.full(len(along), np.nan)
    if segments:
        seg = np.asarray(segments)
        aa, bb = seg[:, 0], seg[:, 1]
    for i, at in enumerate(along):
        if not segments:
            continue
        hit = (np.minimum(aa[:, 0], bb[:, 0]) <= at) & (at < np.maximum(aa[:, 0], bb[:, 0]))
        a, b = aa[hit], bb[hit]
        hits = a[:, 1]+(b[:, 1]-a[:, 1])*(at-a[:, 0])/(b[:, 0]-a[:, 0])
        hits = hits[abs(hits) <= search_mm]
        if len(hits):
            offsets[i] = hits[np.argmin(abs(hits))]
    good = np.isfinite(offsets)
    result = {'span_mm': float(length), 'samples': len(along), 'coverage': float(good.mean()),
              'tolerance_mm': tolerance_mm}
    if good.sum() < 3:
        return {**result, 'pass': False, 'reason': 'insufficient boundary coverage'}
    slope, intercept = np.polyfit(along[good], offsets[good], 1)
    residual = (offsets[good]-(slope*along[good]+intercept))/np.sqrt(1+slope*slope)
    worst = int(np.argmax(abs(residual)))
    point = start+tangent*along[good][worst]+normal*offsets[good][worst]
    error = float(abs(residual).max())
    result.update(max_normal_error_mm=error, peak_to_peak_mm=float(np.ptp(residual)),
                  rms_mm=float(np.sqrt(np.mean(residual**2))), worst_xy_mm=point.tolist(),
                  pass_=bool(good.all() and error <= tolerance_mm))
    result['pass'] = result.pop('pass_')
    return result


def check(path, contracts):
    parts = load_parts(path)
    transform = np.asarray(contracts.get('coordinate_transform', np.eye(4)), float)
    if transform.shape != (4, 4):
        raise ValueError('coordinate_transform must be a 4x4 row-vector matrix')
    sections = {}
    reports = []
    for run in contracts['runs']:
        matches = [mesh for name, mesh in parts if name == run['part']]
        if len(matches) != 1:
            raise ValueError(f"{run['name']}: expected one part named {run['part']}, found {len(matches)}")
        for height in run['heights_mm']:
            key = (run['part'], height)
            if key not in sections:
                mesh = matches[0]
                v = (np.c_[mesh.vertices, np.ones(len(mesh.vertices))] @ transform)[:, :3]
                solid = md.Manifold(md.Mesh64(v, np.asarray(mesh.faces, dtype=np.uint64)))
                if solid.status() != md.Error.NoError:
                    raise ValueError(f'{key}: invalid solid for sectioning')
                sections[key] = solid.slice(height).to_polygons()
            report = measure_run(sections[key], run['start'], run['end'],
                                 run.get('search_mm', 2.0), run.get('spacing_mm', 0.025),
                                 run.get('tolerance_mm', 0.02))
            reports.append({'name': run['name'], 'part': run['part'], 'height_mm': height, **report})
    return {'model': str(path), 'runs': reports, 'pass': bool(reports) and all(r['pass'] for r in reports)}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('model')
    ap.add_argument('--contracts', type=Path, required=True)
    ap.add_argument('--json', type=Path)
    args = ap.parse_args()
    result = check(args.model, json.loads(args.contracts.read_text()))
    for run in result['runs']:
        print('PASS' if run['pass'] else 'FAIL STRAIGHT_EDGE_DRIFT', json.dumps(run), flush=True)
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(result, indent=2))
    return 0 if result['pass'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
