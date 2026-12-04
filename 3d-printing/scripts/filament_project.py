"""Write one closed solid per filament into a copy of a Bambu project, and check the parts.

The route for multi-colour relief (colour-relief-pipeline.md): every colour is its own closed
volume standing on the bed, so the slicer prints exactly the filament you allocated, at the
depth you built. Painted faces (bambu-studio-ai build_project) only colour the outside.

    from filament_project import man, tm, union, shell, write_project, check_parts
    parts = [('orange', 3, orange_solid), ('glow', 6, glow_solid), ...]   # (name, slot, Manifold)
    print(check_parts(parts))            # raises on overlaps, a split first layer or a colour flush on another
    write_project('accepted.3mf', 'out_unsliced.3mf', parts, 'Black Cat v2',
                  solid_infill={'orange', 'glow'}, tower_xy=(298, 280))

The template is a Bambu Studio project for the target printer (the accepted previous version,
or any H2C job the user saved). Its settings, filament slots and layer pauses are kept; its
meshes, slice and thumbnails are dropped, so slice the output afresh (slice_project.py).
Parts are placed in bed coordinates, the same frame as the template's build item.
"""
import copy
import json
import math
import zipfile
import xml.etree.ElementTree as ET

import numpy as np
import trimesh
import manifold3d as m3

from surface_health import collapse_degenerate_edges

CORE = 'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'
PROD = 'http://schemas.microsoft.com/3dmanufacturing/production/2015/06'
for _prefix, _ns in [('', CORE), ('p', PROD), ('BambuStudio', 'http://schemas.bambulab.com/package/2021')]:
    ET.register_namespace(_prefix, _ns)
NS = '{' + CORE + '}'


def man(mesh):
    """trimesh -> Manifold in double precision (float32 collapses short edges on fine curves)."""
    value = m3.Manifold(m3.Mesh64(np.asarray(mesh.vertices, dtype=np.float64), np.asarray(mesh.faces, dtype=np.uint64)))
    assert value.status() == m3.Error.NoError, value.status()
    return value


def tm(value):
    """Manifold -> trimesh, with numerically zero-length edges contracted (bounded, topology-checked)."""
    mesh = value.to_mesh64()
    return collapse_degenerate_edges(trimesh.Trimesh(np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts), process=False))


def union(parts):
    return m3.Manifold.batch_boolean(parts, m3.OpType.Add)


def shell(value, depth):
    """The top `depth` mm of a solid, following a curved roof (a constant-Z cut would not)."""
    return (value - value.translate((0, 0, -depth))).as_original()


def flush_tops(parts, tol=.005, min_mm2=.5):
    """Flat tops of two colours that meet at the same height: one colour carrying on the other's flat
    surface with no step between them. On relief this is almost always a defect: an element's colour
    claimed a rim of the surface it lies on (Vampire Coffin v2's green 'bleed' beside the fingers, 15 Oct
    2026). Returns [{'colours', 'z', 'mm2': {colour: flat area touching the other}}] for pairs where the
    smaller side exceeds min_mm2. A flat inlay that is meant to be flush is passed to check_parts as
    allow_flush."""
    levels = {}
    for name, _, v in parts:
        raw = v.to_mesh64()   # normals and areas only: no repair (zero-area faces have no normal)
        mesh = trimesh.Trimesh(np.asarray(raw.vert_properties)[:, :3], np.asarray(raw.tri_verts), process=False)
        flat = mesh.face_normals[:, 2] > .9999
        z = np.round(mesh.triangles_center[flat, 2], 2); area = mesh.area_faces[flat]
        for level in np.unique(z):
            if area[z == level].sum() > .05:
                levels.setdefault(float(level), []).append((name, v))
    found = []
    for z, owners in sorted(levels.items()):
        if len(owners) < 2:
            continue
        # The part's flat top at z; the opening drops the thin bands where its sloped walls cross z.
        region = {n: (v.slice(z - tol) - v.slice(z + tol)).offset(-.05).offset(.05) for n, v in owners}
        names = [n for n, _ in owners]
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                if (region[a].offset(.05) ^ region[b]).area() < 1e-3:
                    continue
                touching = {n: sum(c.area() for c in region[n].decompose() if (c.offset(.05) ^ region[m]).area() > 1e-3)
                            for n, m in [(a, b), (b, a)]}
                if min(touching.values()) > min_mm2:
                    found.append({'colours': [a, b], 'z': z, 'mm2': {n: round(s, 2) for n, s in touching.items()}})
    return found


def section_overlap(parts, layer=.2):
    """Overlap volume as the slicer sees it: summed over every layer's mid-height section. Use it where
    parts share long exactly coincident walls (an engraved groove beside the surface it is cut from):
    Manifold's 3D union then mis-merges and reports tens of mm3 lost that no layer section shows."""
    zmax = max(v.bounding_box()[5] for _, _, v in parts); overlap = 0.
    for z in np.arange(layer / 2, zmax + layer, layer):
        sections = [v.slice(float(z)) for _, _, v in parts]
        overlap += (sum(s.area() for s in sections) - m3.CrossSection.batch_boolean(sections, m3.OpType.Add).area()) * layer
    return overlap


def check_parts(parts, overlap_mm3=0.01, allow_flush=(), overlap_method='union', bed_regions=1):
    """Parts must not overlap, and their first layer must be one connected region (abutting
    colours fuse side by side in each printed layer, so connection is judged on the bed section).
    No colour may lie flush on another's flat top (flush_tops); allow_flush lists deliberate
    flush pairs as (colour, colour). overlap_method 'sections' measures the overlap per layer
    (section_overlap) for parts with coincident walls; the limit is then 0.05 mm3. bed_regions: the
    first layer's region count where a connected part deliberately meets the bed in separate feet (a lid's
    sprung arms, split by their tip gaps); check that the part is one solid yourself."""
    whole = union([v for _, _, v in parts])
    if overlap_method == 'sections':
        overlap = section_overlap(parts); overlap_mm3 = max(overlap_mm3, .05)
    else:
        overlap = sum(v.volume() for _, _, v in parts) - whole.volume()
    if abs(overlap) >= overlap_mm3:
        raise ValueError(f'filament parts overlap by {overlap:.4f} mm3')
    bed = m3.CrossSection.batch_boolean([v.slice(.1) for _, _, v in parts], m3.OpType.Add)
    regions = [r for r in bed.offset(.001).decompose() if r.area() > 1e-5]
    if len(regions) != bed_regions:
        raise ValueError(f'first layer splits into {len(regions)} regions: {[round(r.area(), 2) for r in regions]} mm2')
    reach = {}
    for name, _, v in parts:   # every colour stands on the bed: its first layer covers its whole plan
        plan = m3.CrossSection(v.project().to_polygons(), m3.FillRule.Positive).area()
        reach[name] = {'plan_mm2': round(plan, 2), 'first_layer_mm2': round(v.slice(.1).area(), 2)}
    allowed = {frozenset(p) for p in allow_flush}
    flush = [f for f in flush_tops(parts) if frozenset(f['colours']) not in allowed]
    if flush:
        raise ValueError(f'colours lie flush on a neighbour\'s flat top (drape them instead): {flush}')
    return {'parts_overlap_mm3': overlap, 'overlap_method': overlap_method, 'first_layer_regions': len(regions), 'columns': reach,
            'flush_tops_allowed': [f for f in flush_tops(parts) if frozenset(f['colours']) in allowed]}


def write_project(template, path, parts, title, solid_infill=(), tower_xy=None, colours=None):
    """parts: [(name, filament slot 1-based, Manifold in bed mm)], all in one object named title; or a plate
    setup: [{'name': object name, 'plate': n (1-based), 'parts': [(name, slot, Manifold in that plate's bed mm)]}],
    one object per physical piece (see write_objects). solid_infill: part names that get 100 % local infill
    (light colours meant to read as solid). tower_xy: set the prime tower on at that bed position (a project
    derived from a template inherits its tower setting, which may be off). colours: slot colours (plate setup only)."""
    if parts and isinstance(parts[0], dict):
        return write_objects(template, path, parts, title, solid_infill, tower_xy, colours)
    with zipfile.ZipFile(template) as z:
        bodies = {n: z.read(n) for n in z.namelist()}
    root = ET.fromstring(bodies['3D/3dmodel.model'])
    item = root.find('./' + NS + 'build/' + NS + 'item')
    transform = np.asarray(item.get('transform').split(), float).reshape(4, 3)
    inv = np.linalg.inv(transform[:3]); offset = transform[3]
    owner = next(ob for ob in root.findall('./' + NS + 'resources/' + NS + 'object') if ob.get('id') == item.get('objectid'))
    owner_id = owner.get('id'); comps = owner.find(NS + 'components'); comps.clear()
    objroot = ET.Element(NS + 'model', {'unit': 'millimeter'}); resources = ET.SubElement(objroot, NS + 'resources')
    cfg = ET.fromstring(bodies['Metadata/model_settings.config'])
    cfgowner = next(ob for ob in cfg.findall('object') if ob.get('id') == owner_id)
    for p in list(cfgowner.findall('part')):
        cfgowner.remove(p)
    for k, (name, extruder, value) in enumerate(parts, 1):
        mesh = tm(value); vertices = (mesh.vertices - offset) @ inv
        ob = ET.SubElement(resources, NS + 'object', {'id': str(k), 'type': 'model'})
        mm = ET.SubElement(ob, NS + 'mesh'); vs = ET.SubElement(mm, NS + 'vertices'); fs = ET.SubElement(mm, NS + 'triangles')
        for v in vertices:
            ET.SubElement(vs, NS + 'vertex', {axis: format(float(x), '.17g') for axis, x in zip('xyz', v)})
        for f in mesh.faces:
            ET.SubElement(fs, NS + 'triangle', {a: str(int(v)) for a, v in zip(('v1', 'v2', 'v3'), f)})
        ET.SubElement(comps, NS + 'component', {'{' + PROD + '}path': '/3D/Objects/object_1.model', 'objectid': str(k),
                                                'transform': '1 0 0 0 1 0 0 0 1 0 0 0'})
        part = ET.SubElement(cfgowner, 'part', {'id': str(k), 'subtype': 'normal_part'})
        for key, val in [('name', name), ('matrix', '1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1'), ('extruder', str(extruder))]:
            ET.SubElement(part, 'metadata', {'key': key, 'value': val})
        if name in solid_infill:
            ET.SubElement(part, 'metadata', {'key': 'sparse_infill_density', 'value': '100%'})
        ET.SubElement(part, 'mesh_stat', {'face_count': str(len(mesh.faces)), 'edges_fixed': '0', 'degenerate_facets': '0',
                                          'facets_removed': '0', 'facets_reversed': '0', 'backwards_edges': '0'})
    missing = set(solid_infill) - {n for n, _, _ in parts}
    if missing:
        raise ValueError(f'solid_infill names no part: {sorted(missing)}')
    ET.SubElement(objroot, NS + 'build')
    for node in root.findall(NS + 'metadata'):
        if node.get('name') == 'Title':
            node.text = title
    for node in cfgowner.findall('metadata'):
        if node.get('key') == 'name':
            node.set('value', title)
        if node.get('face_count') is not None:
            cfgowner.remove(node)
    for plate in cfg.findall('plate'):
        for node in list(plate.findall('metadata')):
            if node.get('key') in ['gcode_file', 'thumbnail_file', 'thumbnail_no_light_file', 'top_file', 'pick_file']:
                plate.remove(node)
    bodies['3D/3dmodel.model'] = ET.tostring(root, encoding='utf-8', xml_declaration=True)
    bodies['3D/Objects/object_1.model'] = ET.tostring(objroot, encoding='utf-8', xml_declaration=True)
    bodies['Metadata/model_settings.config'] = ET.tostring(cfg, encoding='utf-8', xml_declaration=True).replace(b' />', b'/>')
    if tower_xy is not None:
        settings = json.loads(bodies['Metadata/project_settings.config'])
        settings['enable_prime_tower'] = '1'
        settings['wipe_tower_x'] = [f'{tower_xy[0]:g}']; settings['wipe_tower_y'] = [f'{tower_xy[1]:g}']
        bodies['Metadata/project_settings.config'] = json.dumps(settings, indent=4).encode()
    # Drop the old slice and previews (a stale slice can be printed by mistake); settings and pauses stay.
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        for n, b in bodies.items():
            if n.endswith(('.gcode', '.png', '.jpg', '.jpeg', '.md5')) or n == 'Metadata/slice_info.config':
                continue
            if n.startswith('3D/Objects/') and n != '3D/Objects/object_1.model':
                continue
            z.writestr(n, b)


PLATE_GAP = 0.2     # Bambu Studio lays plates 1.2 bed sizes apart: plate 2 of a saved H2C project sits 396 mm right
RELS = 'http://schemas.openxmlformats.org/package/2006/relationships'
MODEL_REL = 'http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel'


def plate_offset(plate, count, bed):
    """Bed-mm offset of plate `plate` (1-based) in a project of `count` plates: ceil(sqrt(count)) columns, further
    rows below (-y). The 2-plate stride was read from a project the user saved; rows were checked by slicing."""
    cols = math.ceil(math.sqrt(count))
    i = plate - 1
    return (i % cols) * bed[0] * (1 + PLATE_GAP), -(i // cols) * bed[1] * (1 + PLATE_GAP)


def bed_size(settings):
    area = [tuple(float(v) for v in p.split('x')) for p in settings['printable_area']]
    return max(x for x, _ in area), max(y for _, y in area)


def trim_filaments(settings, total, keep):
    """Settings with only filament slots 1..keep of the template's `total`, so the project lists the filaments its parts use
    (a 21-slot template otherwise leaves 15 unused filaments in a 6-colour file). Per-filament lists are total, 2, 3 or 4 x total
    long, filament-major (per nozzle variant, or load/unload pairs); flush_volumes_matrix is one total x total block per nozzle;
    the per-preset lists are process, each filament, printer (left at the template's length with one filament kept, they crash
    the slicer CLI: exit 5, no result.json; reindeer cookie cutter, 23 Nov 2026).
    Left alone when total <= 4: a per-nozzle or per-variant list (2 or 4 long) could then pass for a per-filament one."""
    if keep >= total or total <= 4:
        return settings
    out = {}
    for key, v in settings.items():
        if isinstance(v, list) and key == 'flush_volumes_matrix' and len(v) % (total * total) == 0:
            v = [v[(e * total + i) * total + j] for e in range(len(v) // (total * total)) for i in range(keep) for j in range(keep)]
        elif isinstance(v, list) and key in ('different_settings_to_system', 'inherits_group') and len(v) == total + 2:
            v = v[:1 + keep] + v[-1:]
        elif isinstance(v, list) and len(v) in (total, 2 * total, 3 * total, 4 * total):
            v = v[:len(v) // total * keep]
        out[key] = v
    return out


def write_objects(template, path, objects, title, solid_infill=(), tower_xy=None, colours=None):
    """Plate setup: one Bambu object per entry of `objects` ({'name', 'plate', 'parts': [(name, slot, Manifold)]}),
    its parts in that plate's bed mm, placed on its plate. Settings come from the template unchanged (tower_xy and
    colours aside, and filament slots past the highest one the parts use are dropped: trim_filaments); its objects, plates, pauses, previews
    and slice are dropped (add pauses with pauses.py). colours: hex per filament slot from 1,
    written over the template's first len(colours) slot colours (the template needs that many slots).
    Returns {object name: plate}."""
    with zipfile.ZipFile(template) as z:
        bodies = {n: z.read(n) for n in z.namelist()}
    settings = json.loads(bodies['Metadata/project_settings.config'])
    bed, count = bed_size(settings), max(o['plate'] for o in objects)
    slots = max(slot for o in objects for _, slot, _ in o['parts'])
    if slots > len(settings['filament_colour']):
        raise ValueError(f"parts use slot {slots}; the template has {len(settings['filament_colour'])} filaments: pick a template with more")
    if colours:
        if len(colours) > len(settings['filament_colour']):
            raise ValueError(f"{len(colours)} colours for a template with {len(settings['filament_colour'])} filaments")
        for key in ('filament_colour', 'filament_multi_colour'):
            if key in settings:
                settings[key] = list(colours) + settings[key][len(colours):]
    filaments = len(settings['filament_colour'])
    settings = trim_filaments(settings, filaments, slots)
    root = ET.fromstring(bodies['3D/3dmodel.model'])
    resources, build = root.find(NS + 'resources'), root.find(NS + 'build')
    for parent in (resources, build):
        for node in list(parent):
            parent.remove(node)
    cfg = ET.fromstring(bodies['Metadata/model_settings.config'])
    plate0 = cfg.find('plate')
    for node in list(cfg):
        cfg.remove(node)
    files, ids, gids, names = {}, 0, [], [n for o in objects for n, _, _ in o['parts']]
    missing = set(solid_infill) - set(names)
    if missing:
        raise ValueError(f'solid_infill names no part: {sorted(missing)}')
    for g, obj in enumerate(objects, 1):
        meshes = [(name, slot, tm(v)) for name, slot, v in obj['parts']]
        lo, hi = np.vstack([m.vertices for _, _, m in meshes]).min(0), np.vstack([m.vertices for _, _, m in meshes]).max(0)
        centre = np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, 0.0])
        dx, dy = plate_offset(obj['plate'], count, bed)
        objroot = ET.Element(NS + 'model', {'unit': 'millimeter'})
        sub = ET.SubElement(objroot, NS + 'resources')
        fname = f'3D/Objects/object_{g}.model'
        part_ids = []
        for k, (name, slot, mesh) in enumerate(meshes):
            ids += 1; part_ids.append(ids)
            ob = ET.SubElement(sub, NS + 'object', {'id': str(ids), f'{{{PROD}}}UUID': f'{g:04x}{k:04x}-81cb-4c03-9d28-80fed5dfa1dc', 'type': 'model'})
            mm = ET.SubElement(ob, NS + 'mesh'); vs = ET.SubElement(mm, NS + 'vertices'); fs = ET.SubElement(mm, NS + 'triangles')
            for v in mesh.vertices - centre:
                ET.SubElement(vs, NS + 'vertex', {axis: format(float(x), '.17g') for axis, x in zip('xyz', v)})
            for f in mesh.faces:
                ET.SubElement(fs, NS + 'triangle', {a: str(int(v)) for a, v in zip(('v1', 'v2', 'v3'), f)})
        ids += 1; gid = ids
        owner = ET.SubElement(resources, NS + 'object', {'id': str(gid), f'{{{PROD}}}UUID': f'{g:08x}-61cb-4c03-9d28-80fed5dfa1dc', 'type': 'model'})
        comps = ET.SubElement(owner, NS + 'components')
        ocfg = ET.SubElement(cfg, 'object', {'id': str(gid)})
        ET.SubElement(ocfg, 'metadata', {'key': 'name', 'value': obj['name']})
        ET.SubElement(ocfg, 'metadata', {'key': 'extruder', 'value': str(meshes[0][1])})
        for k, (pid, (name, slot, mesh)) in enumerate(zip(part_ids, meshes)):
            ET.SubElement(comps, NS + 'component', {f'{{{PROD}}}path': '/' + fname, 'objectid': str(pid),
                                                    f'{{{PROD}}}UUID': f'{g:04x}{k:04x}-b206-40ff-9872-83e8017abed1',
                                                    'transform': '1 0 0 0 1 0 0 0 1 0 0 0'})
            part = ET.SubElement(ocfg, 'part', {'id': str(pid), 'subtype': 'normal_part'})
            for key, val in [('name', name), ('matrix', '1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1'), ('extruder', str(slot))]:
                ET.SubElement(part, 'metadata', {'key': key, 'value': val})
            if name in solid_infill:
                ET.SubElement(part, 'metadata', {'key': 'sparse_infill_density', 'value': '100%'})
            ET.SubElement(part, 'mesh_stat', {'face_count': str(len(mesh.faces)), 'edges_fixed': '0', 'degenerate_facets': '0',
                                              'facets_removed': '0', 'facets_reversed': '0', 'backwards_edges': '0'})
        ET.SubElement(build, NS + 'item', {'objectid': str(gid), f'{{{PROD}}}UUID': f'{gid:08x}-b1ec-4553-aec9-835e5b724bb4',
                                           'transform': f'1 0 0 0 1 0 0 0 1 {centre[0] + dx:.6f} {centre[1] + dy:.6f} 0',
                                           'printable': '1'})
        files[fname] = ET.tostring(objroot, encoding='utf-8', xml_declaration=True)
        gids.append(gid)
    for p in range(1, count + 1):
        plate = copy.deepcopy(plate0) if plate0 is not None else ET.Element('plate')
        for node in list(plate):
            if node.tag == 'model_instance' or node.get('key') in ('gcode_file', 'thumbnail_file', 'thumbnail_no_light_file', 'top_file', 'pick_file'):
                plate.remove(node)
        for node in plate.findall('metadata'):
            if node.get('key') in ('plater_id', 'plater_name'):
                plate.remove(node)
            elif node.get('key') in ('filament_maps', 'limit_filament_maps') and len(node.get('value', '').split()) == filaments:
                node.set('value', ' '.join(node.get('value').split()[:len(settings['filament_colour'])]))
        # named after what is on it: the template's plate name is another project's (a Halloween label on Santa)
        plate.insert(0, ET.Element('metadata', {'key': 'plater_name', 'value': ', '.join(o['name'] for o in objects if o['plate'] == p)}))
        plate.insert(0, ET.Element('metadata', {'key': 'plater_id', 'value': str(p)}))
        for obj, gid in zip(objects, gids):
            if obj['plate'] == p:
                inst = ET.SubElement(plate, 'model_instance')
                for key, val in (('object_id', gid), ('instance_id', 0), ('identify_id', 500 + gid)):
                    ET.SubElement(inst, 'metadata', {'key': key, 'value': str(val)})
        cfg.append(plate)
    for node in root.findall(NS + 'metadata'):
        if node.get('name') == 'Title':
            node.text = title
    bodies['3D/3dmodel.model'] = ET.tostring(root, encoding='utf-8', xml_declaration=True)
    bodies['Metadata/model_settings.config'] = ET.tostring(cfg, encoding='utf-8', xml_declaration=True).replace(b' />', b'/>')
    rels = ''.join(f' <Relationship Target="/{f}" Id="rel-{k}" Type="{MODEL_REL}"/>\n' for k, f in enumerate(files, 1))
    bodies['3D/_rels/3dmodel.model.rels'] = f'<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="{RELS}">\n{rels}</Relationships>\n'.encode()
    if tower_xy is not None:
        settings['enable_prime_tower'] = '1'
        settings['wipe_tower_x'] = [f'{tower_xy[0]:g}'] * count; settings['wipe_tower_y'] = [f'{tower_xy[1]:g}'] * count
    elif len(settings.get('wipe_tower_x', [])) not in (0, count):
        settings['wipe_tower_x'] = settings['wipe_tower_x'][:1] * count; settings['wipe_tower_y'] = settings['wipe_tower_y'][:1] * count
    bodies['Metadata/project_settings.config'] = json.dumps(settings, indent=4).encode()
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        for n, b in bodies.items():
            if n.endswith(('.gcode', '.png', '.jpg', '.jpeg', '.md5')) or n in ('Metadata/slice_info.config', 'Metadata/cut_information.xml',
                                                                                 'Metadata/custom_gcode_per_layer.xml'):
                continue
            if n.startswith('3D/Objects/') or (n.startswith('Metadata/plate_') and n.endswith('.json')):
                continue
            z.writestr(n, b)
        for n, b in files.items():
            z.writestr(n, b)
    return {o['name']: o['plate'] for o in objects}
