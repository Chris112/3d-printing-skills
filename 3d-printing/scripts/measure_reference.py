"""Measure a character reference image so artwork can be drawn to its proportions.

  measure_reference.py ref.jpg --class black=0,0,0:80 --class face=255,220,220:45 \
                       --class white=255,255,255:20 [--unit black] [--step 40] [--min-area 200]

Each --class is name=R,G,B:tolerance (max per-channel difference). For every class
it prints connected blobs (bounding box, centre, area) and the leftmost/rightmost
pixel on every --step-th row, which together show eye spacing, mask width at each
height, mouth curve and so on.

--unit CLASS normalises everything to that class: origin at the centre of its
widest row, unit = half that width (e.g. the head), Y up. Draw the model in those
units and multiply by your chosen size. Character art is often in 3/4 view; average
the left and right measurements to draw it symmetric.
"""
import argparse
import numpy as np
from PIL import Image
from scipy import ndimage

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('image')
ap.add_argument('--class', dest='classes', action='append', required=True, help='name=R,G,B:tol')
ap.add_argument('--unit', help='class whose widest row defines origin and unit')
ap.add_argument('--step', type=int, default=40, help='row spacing for span profiles, px')
ap.add_argument('--min-area', type=int, default=200, help='smallest blob to report, px')
a = ap.parse_args()

img = np.asarray(Image.open(a.image).convert('RGB')).astype(int)
masks = {}
for spec in a.classes:
    name, rest = spec.split('=')
    rgb, tol = rest.split(':') if ':' in rest else (rest, '40')
    target = np.array([int(v) for v in rgb.split(',')])
    masks[name] = (np.abs(img - target) <= int(tol)).all(axis=2)

origin, unit = (0.0, 0.0), 1.0
if a.unit:
    m = masks[a.unit]
    widths = [(xs.max() - xs.min(), y, (xs.max() + xs.min())/2) for y in range(m.shape[0]) if len(xs := np.where(m[y])[0]) > 1]
    w, y, cx = max(widths)
    origin, unit = (cx, y), w/2
    print(f'unit: {a.unit} widest row y={y}px, centre x={cx:.0f}px, half-width {unit:.0f}px (= 1.0)')
fx = lambda x: (x - origin[0]) / unit
fy = lambda y: (origin[1] - y) / unit
fmt = (lambda v: f'{v:+.3f}') if a.unit else (lambda v: f'{v:.0f}')

for name, m in masks.items():
    print(f'\n[{name}] {m.sum()} px')
    labels, n = ndimage.label(m)
    for i, sl in enumerate(ndimage.find_objects(labels)):
        area = int((labels[sl] == i + 1).sum())
        if area < a.min_area: continue
        y0, y1, x0, x1 = sl[0].start, sl[0].stop - 1, sl[1].start, sl[1].stop - 1
        print(f'  blob x {fmt(fx(x0))}..{fmt(fx(x1))}  y {fmt(fy(y1))}..{fmt(fy(y0))}  centre ({fmt(fx((x0+x1)/2))}, {fmt(fy((y0+y1)/2))})  area {area}px')
    for y in range(0, m.shape[0], a.step):
        xs = np.where(m[y])[0]
        if len(xs): print(f'  row y {fmt(fy(y))}: x {fmt(fx(xs.min()))} .. {fmt(fx(xs.max()))}')
