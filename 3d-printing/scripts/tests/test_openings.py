"""Known-bad test for openings.py (Shower Hooks v1, printed 16 Oct 2026): a hook whose J kept the reference's
20 mm gap and tip height on paper but had a full-round bottom and grew from 15 to 25 mm wide, so towels only
just fit. Run with run.py."""
import subprocess
import sys
import tempfile
from pathlib import Path

import manifold3d as m3
import trimesh

here = Path(__file__).parent.parent


def stl(cs, path, rotate=0, depth=15):
    mesh = m3.Manifold.extrude(cs.rotate(rotate), depth).to_mesh()
    trimesh.Trimesh(mesh.vert_properties[:, :3], mesh.tri_verts).export(path)


def square(x0, y0, x1, y1):
    return m3.CrossSection.square((x1 - x0, y1 - y0)).translate((x0, y0))


# reference: flat-bottomed J, 20 mm clear, 5 mm walls, tip 42 mm up
flat = square(0, 0, 30, 5) + square(0, 0, 5, 42) + square(25, 0, 30, 80)
# known bad: same 20 mm gap and wall ends, but the bottom is a full round U (centreline radius 12.5)
ring = m3.CrossSection.circle(15, 256) - m3.CrossSection.circle(10, 256)
round_u = (ring ^ square(-20, -20, 20, 0)).translate((15, 15)) + square(0, 15, 5, 42) + square(25, 15, 30, 80)
wider = square(0, 0, 32, 5) + square(0, 0, 5, 44) + square(27, 0, 32, 80)
with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    stl(flat, d / 'ref.stl')
    stl(round_u, d / 'round.stl')
    stl(wider, d / 'wider.stl')
    stl(flat, d / 'turned.stl', rotate=90)           # the same J lying on its side: opening faces -x
    stl(flat, d / 'deep.stl', depth=25)              # known bad: the same J, 25 mm wide instead of 15

    def run(model, window, up='+y', *extra):
        r = subprocess.run([sys.executable, str(here / 'openings.py'), '--ref', str(d / 'ref.stl'), '--ref-window=-1,-1,31,50',
                            '--model', str(d / model), f'--window={window}', f'--up={up}', *extra], capture_output=True, text=True)
        return r.returncode, r.stdout

    code, out = run('round.stl', '-1,-1,31,50')
    assert code == 1 and 'NARROWER' in out, out
    code, out = run('ref.stl', '-1,-1,31,50')
    assert code == 0, out
    code, out = run('wider.stl', '-1,-1,33,50')
    assert code == 0, out
    code, out = run('turned.stl', '-50,-1,1,31', up='-x')
    assert code == 0, out
    code, out = run('deep.stl', '-1,-1,31,50')
    assert code == 1 and "'depth': 25.0" in out, out
    code, out = run('deep.stl', '-1,-1,31,50', '+y', '--allow-depth')
    assert code == 0, out
print('round-bottomed and 25 mm wide J fail; same, wider-gap, turned and agreed-width J pass')
