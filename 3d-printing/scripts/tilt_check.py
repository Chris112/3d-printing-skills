"""Will a drop-in lid slip past its ledge if it is tilted? Smallest tilt that passes.

  tilt_check.py --lid 193.2x143.2r19.6 --opening 188x138r17 --thickness 3
  tilt_check.py ... --corner-pads 35        # pads cut each opening corner along 35 mm legs

Models the lid as a rounded-rectangle plate, tilted about any in-plane axis and
twisted in plane, projected onto the ledge opening. Calibration from real prints:
a 193 x 143 mm lid on a 2.6 mm ledge measured 36 degrees here, and those lids did
fall in. 35 mm corner pads raised it to about 60 degrees. Aim for 55+. Rough
geometric model, not a physics simulation; don't treat box depth as a stop.
"""
import argparse, math, re
import manifold3d as md

def rounded(spec):
    w, d, r = map(float, re.fullmatch(r'([\d.]+)x([\d.]+)r([\d.]+)', spec).groups())
    pts = []
    for cx, cy, start in [(w/2-r, d/2-r, 0), (-w/2+r, d/2-r, 90), (-w/2+r, -d/2+r, 180), (w/2-r, -d/2+r, 270)]:
        for k in range(17):
            a = math.radians(start + 90*k/16); pts.append((cx + r*math.cos(a), cy + r*math.sin(a)))
    return md.CrossSection([pts]), w, d

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('--lid', required=True, help='WxDrR of the lid plate, mm')
ap.add_argument('--opening', required=True, help='WxDrR of the ledge opening, mm')
ap.add_argument('--thickness', type=float, default=3.0, help='lid plate thickness, mm')
ap.add_argument('--corner-pads', type=float, default=0, help='leg length of 45-degree corner pads, mm')
a = ap.parse_args()
lid, lw, ld = rounded(a.lid)
hole, hw, hd = rounded(a.opening)
if a.corner_pads:
    leg = a.corner_pads
    tri = md.CrossSection([[(0, 0), (leg, 0), (0, leg)]])
    for sx, sy in [(1, 1), (-1, 1), (-1, -1), (1, -1)]:
        hole = hole - tri.scale((-sx, -sy)).translate((sx*hw/2, sy*hd/2))

def passes(th):
    c, t = math.cos(math.radians(th)), a.thickness*math.sin(math.radians(th))
    for phi in range(0, 91, 3):
        shadow = lid.rotate(-phi).scale((1, c)).offset(t/2, md.JoinType.Round)
        for twist in range(-30, 31, 2):
            if (shadow.rotate(phi + twist) - hole).area() < 1e-3: return True
    return False

found = next((th for th in range(1, 90) if passes(th)), None)
if found is None: print('The lid cannot pass the opening at any tilt.')
else:
    verdict = 'risky: lids at ~36 degrees fell in on real prints' if found < 55 else 'ok'
    print(f'Lid slips past the ledge at about {found} degrees of tilt ({verdict}).')
