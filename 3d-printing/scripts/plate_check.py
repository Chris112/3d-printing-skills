"""Check a Bambu project's plate setup: one object per physical piece, each object on its plate's bed.

The user regroups whatever lands in one object: Shower Hooks v1 went out as a single object holding both hooks
and both toppers, and came back re-saved as four "Assembly" objects, toppers on plate 2 (16 Oct 2026). This
reads the project (its own saves or Bambu's), unions each object's parts and counts the separate bodies, and
checks each object lies inside the bed of the plate its model_instance names. Exit 1 on an object with more
than one body (--allow NAME for a deliberate kit, such as loose pins printed as one object) or off its plate.

  plate_check.py project.3mf
"""
import argparse
import json
import sys
import xml.etree.ElementTree as ET
import zipfile

import manifold3d as m3
import numpy as np

from filament_project import bed_size, plate_offset

CORE = '{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}'
PROD = '{http://schemas.microsoft.com/3dmanufacturing/production/2015/06}'


def affine(text):
    m = np.asarray(text.split(), float).reshape(4, 3)
    return m[:3], m[3]


def objects_of(path):
    """[{'name', 'plate', 'parts': {part name: Manifold in world mm}}], one per build item."""
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read('3D/3dmodel.model'))
        cfg = ET.fromstring(z.read('Metadata/model_settings.config'))
        meshes = {}
        for name in z.namelist():
            if name.startswith('3D/Objects/') and name.endswith('.model'):
                for ob in ET.fromstring(z.read(name)).iter(f'{CORE}object'):
                    mesh = ob.find(f'{CORE}mesh')
                    if mesh is not None:
                        meshes[('/' + name, ob.get('id'))] = mesh
        settings = json.loads(z.read('Metadata/project_settings.config'))
    names = {o.get('id'): next((m.get('value') for m in o.findall('metadata') if m.get('key') == 'name'), o.get('id'))
             for o in cfg.findall('object')}
    part_names = {p.get('id'): next((m.get('value') for m in p.findall('metadata') if m.get('key') == 'name'), p.get('id'))
                  for p in cfg.iter('part')}
    plates = {}
    for plate in cfg.findall('plate'):
        pid = next(int(m.get('value')) for m in plate.findall('metadata') if m.get('key') == 'plater_id')
        for inst in plate.findall('model_instance'):
            plates[next(m.get('value') for m in inst.findall('metadata') if m.get('key') == 'object_id')] = pid
    owners = {o.get('id'): o for o in root.find(f'{CORE}resources').findall(f'{CORE}object')}
    out = []
    for item in root.find(f'{CORE}build').findall(f'{CORE}item'):
        Mi, ti = affine(item.get('transform', '1 0 0 0 1 0 0 0 1 0 0 0'))
        owner, parts = owners[item.get('objectid')], {}
        for comp in owner.iter(f'{CORE}component'):
            Mc, tc = affine(comp.get('transform', '1 0 0 0 1 0 0 0 1 0 0 0'))
            mesh = meshes[(comp.get(f'{PROD}path'), comp.get('objectid'))]
            v = np.array([[float(x.get(a)) for a in 'xyz'] for x in mesh.iter(f'{CORE}vertex')])
            f = np.array([[int(t.get(a)) for a in ('v1', 'v2', 'v3')] for t in mesh.iter(f'{CORE}triangle')], dtype=np.uint64)
            parts[part_names.get(comp.get('objectid'), comp.get('objectid'))] = m3.Manifold(m3.Mesh64((v @ Mc + tc) @ Mi + ti, f))
        out.append(dict(name=names.get(item.get('objectid'), item.get('objectid')), plate=plates.get(item.get('objectid')), parts=parts))
    return out, bed_size(settings), max([o['plate'] or 1 for o in out])


MIN_BODY_MM3 = 1e-3     # smaller shells can't print; unions leave zero-volume ones along shared faces


def check(path, allow=()):
    objects, bed, count = objects_of(path)
    rows, fails = [], []
    for o in objects:
        whole = m3.Manifold()
        for v in o['parts'].values():
            whole += v
        # zero-volume shells that unions of colour parts leave along shared faces are not pieces
        # (Kirby Containers, 28 Oct 2026: 1 body plus 909 shards totalling -9e-14 mm3)
        shells = whole.decompose()
        bodies = sum(1 for b in shells if b.volume() > MIN_BODY_MM3)
        shards = len(shells) - bodies
        x0, y0, _, x1, y1, _ = whole.bounding_box()
        dx, dy = plate_offset(o['plate'] or 1, count, bed)
        on_plate = o['plate'] is not None and x0 >= dx - .01 and x1 <= dx + bed[0] + .01 and y0 >= dy - .01 and y1 <= dy + bed[1] + .01
        row = dict(object=o['name'], plate=o['plate'], parts=sorted(o['parts']), bodies=bodies, shards=shards, on_plate=on_plate)
        rows.append(row)
        if bodies > 1 and o['name'] not in allow:
            fails.append(f"{o['name']}: {bodies} separate bodies in one object (parts {sorted(o['parts'])}): one object per piece")
        if not on_plate:
            fails.append(f"{o['name']}: not inside plate {o['plate']}'s bed")
    return rows, fails


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('project')
    ap.add_argument('--allow', action='append', default=[], help='object name allowed several bodies (a kit)')
    a = ap.parse_args()
    rows, fails = check(a.project, a.allow)
    for r in rows:
        extra = f"  (+{r['shards']} zero-volume shards)" if r['shards'] else ''
        print(f"plate {r['plate']}: {r['object']}  parts {r['parts']}  bodies {r['bodies']}{extra}  {'on plate' if r['on_plate'] else 'OFF PLATE'}")
    for f in fails:
        print('FAIL', f)
    print(f"{'FAIL' if fails else 'PASS'}: {len(rows)} objects on {len({r['plate'] for r in rows})} plates")
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
