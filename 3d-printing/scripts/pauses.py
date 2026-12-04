"""Add magnet/insert pauses to a Bambu Studio project, or list pauses in a sliced one.

  pauses.py add  in.3mf out.3mf --z 71.6 [--z 2.8] [--note "Insert magnets"] [--multicolour]
  pauses.py list sliced.3mf

add: writes Metadata/custom_gcode_per_layer.xml (type 1 = pause, G-code M400 U1).
     Bambu pauses BEFORE printing the layer whose top is at --z, so pass the top
     of the first layer that covers the pocket (pocket top + one layer height).
     Any embedded G-code is dropped so a stale slice without the pause can't be
     printed; re-slice afterwards.
list: prints the Z_HEIGHT of the layer each M400 U1 runs before.
"""
import argparse, sys, zipfile

def pause_xml(zs, note, multicolour):
    layers = ''.join(f'<layer top_z="{z:g}" type="1" extruder="1" color="" extra="{note}" gcode="M400 U1"/>\n'
                     for z in sorted(zs))
    mode = 'MultiAsSingle' if multicolour else 'SingleExtruder'
    return ('<?xml version="1.0" encoding="utf-8"?>\n<custom_gcodes_per_layer>\n<plate>\n<plate_info id="1"/>\n'
            f'{layers}<mode value="{mode}"/>\n</plate>\n</custom_gcodes_per_layer>\n')

def gcode_pauses(path):
    with zipfile.ZipFile(path) as z:
        names = [n for n in z.namelist() if n.endswith('.gcode')]
        if not names: raise SystemExit(f'{path}: no G-code inside; slice it first')
        gcode = z.read(names[0]).decode(errors='replace')
    z_now, found = None, []
    for line in gcode.splitlines():
        if line.startswith('; Z_HEIGHT:'): z_now = float(line.split(':')[1])
        elif line.startswith('M400 U1'): found.append(z_now)
    return found

if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    a_add = sub.add_parser('add'); a_add.add_argument('src'); a_add.add_argument('dst')
    a_add.add_argument('--z', type=float, action='append', required=True)
    a_add.add_argument('--note', default='Insert magnets, marked side up')
    a_add.add_argument('--multicolour', action='store_true', help='project uses more than one filament')
    a_list = sub.add_parser('list'); a_list.add_argument('sliced')
    a = ap.parse_args()
    if a.cmd == 'list':
        found = gcode_pauses(a.sliced)
        print('pauses before layers at Z:', found if found else 'none')
        sys.exit(0)
    with zipfile.ZipFile(a.src) as src, zipfile.ZipFile(a.dst, 'w', zipfile.ZIP_DEFLATED) as dst:
        for n in src.namelist():
            if '.gcode' in n or n == 'Metadata/custom_gcode_per_layer.xml': continue
            dst.writestr(n, src.read(n))
        dst.writestr('Metadata/custom_gcode_per_layer.xml', pause_xml(a.z, a.note, a.multicolour))
    print(f'{a.dst}: pauses before layers at Z {sorted(a.z)}; re-slice before printing')
