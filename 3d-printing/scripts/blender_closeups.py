"""Angled close-up renders of a printable STL, to judge relief that a top-down overlay can't show
(flat plates, lumps, stubs, what passes over what). Runs in background Blender:

  python scripts/run.py --blender blender_closeups.py /path/part.stl /path/out_dir \
      top=0,95 side=-54,10 bottom=0,-80 [--dist 0.13] [--size 900x700]

Each view is name=x,y: the point to look at, in the STL's own mm. The camera sits up and to the
side of it at about 35 degrees from vertical, with a raking key light, black satin material, on
a plaster-coloured wall. Writes out_dir/cu_<name>.png. A PNG still open in a Windows image viewer
is locked; that view is then saved as cu_<name>_new.png with a warning. Exit status 1 if any view
could not be saved at all.
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
if len(argv) < 3 or '-h' in argv or '--help' in argv:
    print(__doc__); sys.exit(0)
stl, out = Path(argv[0]), Path(argv[1]); out.mkdir(parents=True, exist_ok=True)
dist, size, views = 0.13, (900, 700), []
it = iter(argv[2:])
for a in it:
    if a == '--dist': dist = float(next(it))
    elif a == '--size': size = tuple(int(v) for v in next(it).split('x'))
    else:
        name, xy = a.split('='); x, y = (float(v) for v in xy.split(','))
        views.append((name, x / 1000, y / 1000))

bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
scene = bpy.context.scene
try:
    scene.render.engine = 'CYCLES'; scene.cycles.samples = 32; scene.cycles.use_denoising = True
except TypeError as e:
    print('render engine:', e)
scene.render.resolution_x, scene.render.resolution_y = size
scene.world.color = (.25, .25, .25)
scene.view_settings.view_transform = 'AgX'


def material(name, color, rough):
    m = bpy.data.materials.new(name); m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Base Color'].default_value = (*color, 1); bsdf.inputs['Roughness'].default_value = rough
    return m


bpy.ops.wm.stl_import(filepath=str(stl), forward_axis='Y', up_axis='Z')
part = bpy.context.object; part.scale = (.001,) * 3; part.data.materials.append(material('iron', (.03, .032, .034), .45))
# Flat shading draws long thin triangles on simplified tops as streaks and creases that
# aren't in the surface; smooth by angle keeps real edges (rod sides, steps) sharp.
bpy.ops.object.shade_smooth_by_angle(angle=math.radians(30), keep_sharp_edges=True)
bpy.ops.mesh.primitive_plane_add(size=2, location=(0, 0, -.0001))
bpy.context.object.data.materials.append(material('wall', (.44, .405, .35), .85))
bpy.ops.object.light_add(type='AREA', location=(-.17, .17, .35)); bpy.context.object.data.energy = 3.5; bpy.context.object.data.size = .23
bpy.ops.object.light_add(type='AREA', location=(.24, -.07, .28)); bpy.context.object.data.energy = .8; bpy.context.object.data.size = .3
bpy.ops.object.empty_add(location=(0, 0, 0)); target = bpy.context.object
bpy.ops.object.camera_add(); cam = bpy.context.object; cam.data.lens = 60; scene.camera = cam
track = cam.constraints.new('TRACK_TO'); track.target = target
track.track_axis = 'TRACK_NEGATIVE_Z'; track.up_axis = 'UP_Y'
failed = []
for name, x, y in views:
    target.location = (x, y, .002)
    tilt = math.radians(35)
    cam.location = Vector((x, y, .002)) + dist * Vector((.35, -math.sin(tilt), math.cos(tilt)))
    for path in (out / f'cu_{name}.png', out / f'cu_{name}_new.png'):
        scene.render.filepath = str(path)
        try:
            bpy.ops.render.render(write_still=True)
            print('wrote', path); break
        except RuntimeError:
            print(f'WARNING: could not save {path} (open in a viewer?)')
    else:
        failed.append(name)
if failed:
    print('FAILED:', ', '.join(failed)); sys.exit(1)
